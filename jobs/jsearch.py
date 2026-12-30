"""Turn one JSearch result into the fields JobPosting stores."""
from datetime import datetime, timezone


def parse_result(r):
    experience = r.get("job_required_experience") or {}
    months = experience.get("required_experience_in_months")

    if r.get("job_is_remote"):
        location = "Remote"
    else:
        location = ", ".join(part for part in (r.get("job_city"), r.get("job_state")) if part)

    # Many v5 results have no post date. We only ask for jobs from the past week,
    # so when it's missing, today is a fair stand-in.
    if r.get("job_posted_at_timestamp"):
        posted_at = datetime.fromtimestamp(r["job_posted_at_timestamp"], tz=timezone.utc)
    elif r.get("job_posted_at_datetime_utc"):
        from django.utils.dateparse import parse_datetime
        posted_at = parse_datetime(r["job_posted_at_datetime_utc"])
    else:
        posted_at = datetime.now(tz=timezone.utc)

    yearly = (r.get("job_salary_period") or "").upper() == "YEAR"
    return {
        "external_id": r["job_id"],
        "title": (r.get("job_title") or "")[:255],
        "company": (r.get("employer_name") or "")[:255],
        "location": location[:255],
        "description": r.get("job_description") or "",
        "url": r.get("job_apply_link") or "",
        "publisher": (r.get("job_publisher") or "")[:255],
        "salary_min": int(r["job_min_salary"]) if yearly and r.get("job_min_salary") else None,
        "salary_max": int(r["job_max_salary"]) if yearly and r.get("job_max_salary") else None,
        "posted_at": posted_at,
        # JSearch's own reading of the experience requirement, used when the text has none
        "hint_min_years": months // 12 if isinstance(months, int) else None,
        "hint_entry_level": bool(experience.get("no_experience_required")),
    }
