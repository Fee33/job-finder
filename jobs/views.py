import csv
from urllib.parse import urlencode

from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from jobs import analytics, profile
from jobs.models import JobPosting
from jobs.selectors import best_new_jobs, role_choices, set_status

STATUSES = {choice for choice, _ in JobPosting.STATUS_CHOICES}
ACTIONS = [("applied", "Applied"), ("skipped", "Skip"), ("closed", "Closed")]


def _filters(params):
    """Read the filter form, falling back to the defaults in profile.py on bad input."""
    def as_int(name, default, low, high):
        try:
            return max(low, min(high, int(params.get(name, default))))
        except (TypeError, ValueError):
            return default
    return {
        "min_score": as_int("min_score", profile.APPLY_THRESHOLD, 0, 100),
        "days": as_int("days", profile.MAX_POSTING_AGE_DAYS, 1, 90),
        "role": params.get("role") or None,
    }


def job_list(request):
    filters = _filters(request.GET)
    groups, summary = best_new_jobs(**filters)
    now = timezone.now()
    for group in groups:
        group["age_days"] = (now - group["job"].posted_at).days
    return render(request, "jobs/job_list.html", {
        "groups": groups,
        "summary": summary,
        "filters": filters,
        "roles": role_choices(),
        "actions": ACTIONS,
        "query": urlencode({k: v for k, v in filters.items() if v is not None}),
    })


@require_POST
def mark_job(request, pk):
    job = get_object_or_404(JobPosting, pk=pk)
    status = request.POST.get("status")
    if status in STATUSES:
        set_status(job, status)
    query = request.POST.get("query", "")
    return redirect(f"/?{query}" if query else "/")


def export_csv(request):
    """The current filtered list as a CSV, for a spreadsheet or pandas."""
    groups, _ = best_new_jobs(**_filters(request.GET))
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="job_matches.csv"'
    writer = csv.writer(response)
    writer.writerow(["id", "fit_score", "title", "company", "location", "other_locations", "role_type",
                     "entry_level", "min_years", "clearance_sponsored", "skills_matched",
                     "skills_missing", "salary_min", "salary_max", "posted_at", "source", "url"])
    for group in groups:
        j = group["job"]
        writer.writerow([j.pk, j.fit_score, j.title, j.company, j.location, "; ".join(group["others"]),
                         j.role_type, j.is_entry_level, j.min_years, j.clearance_obtainable,
                         "; ".join(j.skills_matched), "; ".join(j.skills_missing), j.salary_min,
                         j.salary_max, j.posted_at.date().isoformat() if j.posted_at else "",
                         j.publisher or j.source, j.url])
    return response


def insights(request):
    roles_by_area = analytics.postings_by_role_and_area()
    chart_data = {
        "exclusions": analytics.exclusion_reasons(),
        "skills": analytics.skill_demand(),
        "clearance": analytics.clearance_by_area(),
        "roles": roles_by_area,
        "daily": analytics.postings_per_day(),
    }
    return render(request, "jobs/insights.html", {
        "overview": analytics.overview(),
        "chart_data": chart_data,
        "salaries": analytics.salary_by_role(),
        "sources": analytics.source_yield(),
        # Give every bar row the same room, whatever the number of rows
        "heights": {
            "skills": 60 + 30 * len(chart_data["skills"]["rows"]),
            "exclusions": 60 + 30 * len(chart_data["exclusions"]),
            "roles": 60 + 40 * len(roles_by_area),
        },
        **chart_data,
    })
