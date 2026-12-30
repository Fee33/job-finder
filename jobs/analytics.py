"""Aggregations for the Market Insights page.

Each function answers one question about the postings collected so far. The same
questions are written as raw SQL in analysis/queries.sql.
"""
import re
from statistics import median, quantiles

from django.db.models import Avg, Count, Q
from django.db.models.functions import TruncDate

from jobs import profile
from jobs.models import JobPosting

RICHMOND_AREA = ["richmond", "glen allen", "henrico", "chesterfield", "midlothian",
                 "mechanicsville", "short pump"]
DC_AREA = ["washington", "district of columbia", "arlington", "alexandria", "mclean", "tysons",
           "reston", "herndon", "fairfax", "falls church", "vienna", "chantilly", "bethesda",
           "silver spring", "rockville", "crystal", "rosslyn", "manassas", "sterling",
           "ashburn", "laurel", "annapolis", "columbia", "hanover", "gaithersburg"]

# Skills that show up often in postings but aren't in profile.py's two lists
MARKET_SKILLS = {
    "Spring": [r"\bspring( boot)?\b"],
    "TypeScript": [r"\btypescript\b"],
    "Excel": [r"\bexcel\b"],
    "Agile/Scrum": [r"\bagile\b", r"\bscrum\b"],
    "Jira": [r"\bjira\b"],
    "Kafka": [r"\bkafka\b"],
    "Databricks": [r"\bdatabricks\b"],
    "Terraform": [r"\bterraform\b"],
}

# Role types that aren't the tech jobs this tool is looking for
NOT_TARGET_ROLES = ["other", "non_tech"]
REASON_LABELS = {"non_tech role": "non-tech role (HR, finance, sales)", "not a tech role": "not a tech job"}
SOURCE_LABELS = {"adzuna": "Adzuna", "jsearch": "JSearch"}
MIN_FULL_TEXT_SAMPLE = 30


def area_of(location):
    loc = (location or "").lower()
    if any(place in loc for place in RICHMOND_AREA):
        return "Richmond area"
    if any(place in loc for place in DC_AREA):
        return "DC area"
    return "Other"


def overview():
    """Headline numbers for the KPI row."""
    all_jobs = JobPosting.objects.all()
    total = all_jobs.count()
    passed = all_jobs.filter(exclude_reason="").count()
    return {
        "total": total,
        "passed": passed,
        "passed_pct": round(100 * passed / total) if total else 0,
        "strong": all_jobs.filter(exclude_reason="", fit_score__gte=profile.APPLY_THRESHOLD).count(),
        "applied": all_jobs.filter(status="applied").count(),
        "threshold": profile.APPLY_THRESHOLD,
    }


def exclusion_reasons():
    """Why postings were filtered out, largest first. 'needs N+ yrs' reasons are combined."""
    counts = {}
    rows = (JobPosting.objects.exclude(exclude_reason="")
            .values("exclude_reason").annotate(n=Count("id")))
    for row in rows:
        reason = row["exclude_reason"]
        label = "needs 3+ years" if reason.startswith("needs ") else REASON_LABELS.get(reason, reason)
        counts[label] = counts.get(label, 0) + row["n"]
    return sorted(({"label": k, "count": v} for k, v in counts.items()), key=lambda r: -r["count"])


def skill_demand(limit=12):
    """Share of target-role postings that mention each skill, and whether it's on my resume.

    Uses JSearch postings when there are enough of them, since Adzuna only sends a
    short snippet of each description and would undercount every skill.
    """
    base = (JobPosting.objects.filter(is_senior=False)
            .exclude(role_type__in=NOT_TARGET_ROLES).exclude(description=""))
    sample = base.filter(source="jsearch")
    full_text = sample.count() >= MIN_FULL_TEXT_SAMPLE
    if not full_text:
        sample = base
    descriptions = [f"{t}\n{d}" for t, d in sample.values_list("title", "description")]
    n = len(descriptions)

    groups = [(label, patterns, True) for label, patterns in profile.MY_SKILLS.items()]
    groups += [(label, patterns, False) for label, patterns in profile.GAP_SKILLS.items()]
    groups += [(label, patterns, False) for label, patterns in MARKET_SKILLS.items()]

    rows = []
    for label, patterns, have in groups:
        compiled = [re.compile(p, re.I) for p in patterns]
        hits = sum(1 for text in descriptions if any(p.search(text) for p in compiled))
        if hits:
            rows.append({"label": label, "have": have, "count": hits,
                         "pct": round(100 * hits / n, 1) if n else 0})
    rows.sort(key=lambda r: -r["count"])
    return {"rows": rows[:limit], "n": n, "full_text": full_text}


def clearance_by_area():
    """How often tech postings in each area require an existing clearance."""
    totals = {}
    for location, cleared in (JobPosting.objects.exclude(role_type__in=NOT_TARGET_ROLES)
                              .values_list("location", "requires_clearance")):
        area = area_of(location)
        if area == "Other":
            continue
        t = totals.setdefault(area, {"area": area, "total": 0, "cleared": 0})
        t["total"] += 1
        t["cleared"] += int(cleared)
    rows = sorted(totals.values(), key=lambda r: r["area"])
    for r in rows:
        r["pct"] = round(100 * r["cleared"] / r["total"], 1) if r["total"] else 0
    return rows


def postings_by_role_and_area():
    """Count of target-role postings by role type, split by area."""
    table = {}
    for role, location in (JobPosting.objects.exclude(role_type__in=NOT_TARGET_ROLES)
                           .values_list("role_type", "location")):
        area = area_of(location)
        if area == "Other":
            continue
        row = table.setdefault(role, {"role": role, "Richmond area": 0, "DC area": 0})
        row[area] += 1
    return sorted(table.values(), key=lambda r: -(r["Richmond area"] + r["DC area"]))


def salary_by_role(min_n=5):
    """Median and middle 50% of posted yearly salary by role, for roles with enough data."""
    by_role = {}
    for role, low, high in (JobPosting.objects.exclude(role_type__in=NOT_TARGET_ROLES)
                            .filter(is_senior=False, salary_min__gte=20000)
                            .values_list("role_type", "salary_min", "salary_max")):
        mid = (low + high) / 2 if high and high >= low else low
        by_role.setdefault(role, []).append(mid)
    rows = []
    for role, values in by_role.items():
        if len(values) < min_n:
            continue
        q1, _, q3 = quantiles(values, n=4)
        rows.append({"role": role, "n": len(values), "median": round(median(values)),
                     "p25": round(q1), "p75": round(q3)})
    return sorted(rows, key=lambda r: -r["median"])


def postings_per_day(days=30):
    """New postings per day over the last N full days, by date posted (today is left out
    because it's only partly over)."""
    from datetime import timedelta
    from django.utils import timezone
    today = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
    rows = (JobPosting.objects.filter(posted_at__gte=today - timedelta(days=days), posted_at__lt=today)
            .annotate(day=TruncDate("posted_at")).values("day")
            .annotate(n=Count("id")).order_by("day"))
    return [{"day": r["day"].isoformat(), "count": r["n"]} for r in rows]


def source_yield():
    """How many postings each API brought in, and how many survived the filters."""
    rows = (JobPosting.objects.values("source")
            .annotate(total=Count("id"),
                      passed=Count("id", filter=Q(exclude_reason="")),
                      avg_score=Avg("fit_score", filter=Q(exclude_reason="")))
            .order_by("-total"))
    return [{"source": SOURCE_LABELS.get(r["source"], r["source"]), "total": r["total"], "passed": r["passed"],
             "pct": round(100 * r["passed"] / r["total"], 1) if r["total"] else 0,
             "avg_score": round(r["avg_score"]) if r["avg_score"] is not None else None}
            for r in rows]
