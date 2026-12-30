from django.core.management.base import BaseCommand
from django.utils import timezone

from jobs import profile
from jobs.selectors import best_new_jobs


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
        groups, summary = best_new_jobs(min_score=min_score, role=role, days=days)

        self.stdout.write(f"{summary['saved']} saved, {summary['excluded']} excluded, "
                          f"{summary['handled']} already handled, {summary['matches']} new jobs scored "
                          f"{min_score}+ in the last {days} days\n")
        for reason, n in summary["excluded_by_reason"]:
            self.stdout.write(f"  excluded {n:>4}  {reason}")
        self.stdout.write("")

        for group in groups[:limit]:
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
