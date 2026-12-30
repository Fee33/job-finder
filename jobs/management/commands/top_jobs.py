from collections import Counter
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from jobs import profile
from jobs.dedupe import duplicate_key
from jobs.models import JobPosting


class Command(BaseCommand):
    help = "List new jobs that best fit my resume, highest score first, one row per job"

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=25)
        parser.add_argument("--min-score", type=int, default=profile.APPLY_THRESHOLD)
        parser.add_argument("--role", help="Only this role_type, e.g. data_analyst")
        parser.add_argument("--days", type=int, default=profile.MAX_POSTING_AGE_DAYS,
                            help="Only postings this many days old or newer")

    def handle(self, *args, limit, min_score, role, days, **opts):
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

        # One entry per job: the best-scoring copy, plus the other cities it's listed in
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

        self.stdout.write(f"{everything.count()} saved, {sum(excluded.values())} excluded, "
                          f"{len(handled)} already handled, {len(groups)} new jobs scored {min_score}+ "
                          f"in the last {days} days\n")
        for reason, n in excluded.most_common():
            self.stdout.write(f"  excluded {n:>4}  {reason}")
        self.stdout.write("")

        for group in list(groups.values())[:limit]:
            job = group["job"]
            tags = [f"posted {(now - job.posted_at).days}d ago", job.publisher or job.source]
            if job.is_entry_level:
                tags.append("entry-level")
            if job.clearance_obtainable:
                tags.append("clearance sponsored")
            if job.min_years is not None:
                tags.append(f"{job.min_years} yrs")
            self.stdout.write(self.style.SUCCESS(f"#{job.pk} [{job.fit_score:>3}] {job.title} - {job.company}"))
            where = job.location + (f" (also: {'; '.join(group['others'])})" if group["others"] else "")
            self.stdout.write(f"      {where} | {job.role_type} | {', '.join(tags)}")
            self.stdout.write(f"      have: {', '.join(job.skills_matched) or '-'}"
                              f"   missing: {', '.join(job.skills_missing) or '-'}")
            self.stdout.write(f"      {job.url}\n")

        self.stdout.write("Done with one? python manage.py mark applied|skipped|closed <#id> [<#id> ...]")
