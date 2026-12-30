"""Queries shared by the web pages and the management commands."""
from collections import Counter
from datetime import timedelta

from django.utils import timezone

from jobs import profile
from jobs.dedupe import duplicate_key
from jobs.models import JobPosting


def best_new_jobs(min_score=profile.APPLY_THRESHOLD, role=None, days=profile.MAX_POSTING_AGE_DAYS):
    """New jobs worth reviewing, best first, one entry per job.

    Returns (groups, summary). Each group is {"job": best-scoring copy, "others": other locations}.
    """
    now = timezone.now()
    everything = JobPosting.objects.all()
    excluded = Counter(everything.exclude(exclude_reason="").values_list("exclude_reason", flat=True))

    # Jobs I've already applied to, skipped or found closed, in any city
    handled = {duplicate_key(c, t) for c, t in
               everything.exclude(status="new").values_list("company", "title")}
    # If any copy of a job was excluded (e.g. JSearch's full text says "5+ years"),
    # trust that over a shorter copy that missed it
    excluded_keys = {duplicate_key(c, t) for c, t in
                     everything.exclude(exclude_reason="").values_list("company", "title")}
    skip_companies = [name.lower() for name in profile.SKIP_COMPANIES]

    jobs = everything.filter(status="new", exclude_reason="", fit_score__gte=min_score,
                             posted_at__gte=now - timedelta(days=days))
    if role:
        jobs = jobs.filter(role_type=role)

    groups = {}
    for job in jobs.order_by("-fit_score", "-posted_at"):
        key = duplicate_key(job.company, job.title)
        if key in handled or key in excluded_keys or any(name in job.company.lower() for name in skip_companies):
            continue
        if key in groups:
            group = groups[key]
            if job.location != group["job"].location and job.location not in group["others"]:
                group["others"].append(job.location)
        else:
            groups[key] = {"job": job, "others": []}

    summary = {
        "saved": everything.count(),
        "excluded": sum(excluded.values()),
        "excluded_by_reason": excluded.most_common(),
        "handled": len(handled),
        "matches": len(groups),
    }
    return list(groups.values()), summary


def set_status(job, status):
    """Give a job and its copies in other cities the same status. Returns how many rows changed."""
    key = duplicate_key(job.company, job.title)
    copies = [j for j in JobPosting.objects.filter(company__iexact=job.company)
              if duplicate_key(j.company, j.title) == key]
    now = timezone.now()
    for copy in copies:
        copy.status = status
        copy.status_changed_at = now
    JobPosting.objects.bulk_update(copies, ["status", "status_changed_at"])
    return len(copies)


def role_choices():
    return list(JobPosting.objects.exclude(role_type="").order_by("role_type")
                .values_list("role_type", flat=True).distinct())
