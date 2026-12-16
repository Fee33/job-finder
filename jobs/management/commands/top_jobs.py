from collections import Counter

from django.core.management.base import BaseCommand
from jobs.models import JobPosting
from jobs import profile


class Command(BaseCommand):
    help = "List the jobs that best fit my resume, highest score first"

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=25)
        parser.add_argument("--min-score", type=int, default=profile.APPLY_THRESHOLD)
        parser.add_argument("--role", help="Only this role_type, e.g. data_analyst")

    def handle(self, *args, limit, min_score, role, **opts):
        everything = JobPosting.objects.all()
        excluded = Counter(everything.exclude(exclude_reason="").values_list("exclude_reason", flat=True))

        jobs = everything.filter(exclude_reason="", fit_score__gte=min_score)
        if role:
            jobs = jobs.filter(role_type=role)
        total = jobs.count()

        self.stdout.write(f"{everything.count()} saved, {sum(excluded.values())} excluded, "
                          f"{total} scored {min_score}+\n")
        for reason, n in excluded.most_common():
            self.stdout.write(f"  excluded {n:>4}  {reason}")
        self.stdout.write("")

        for job in jobs.order_by("-fit_score", "-posted_at")[:limit]:
            tags = []
            if job.is_entry_level:
                tags.append("entry-level")
            if job.clearance_obtainable:
                tags.append("clearance sponsored")
            if job.min_years is not None:
                tags.append(f"{job.min_years} yrs")
            self.stdout.write(self.style.SUCCESS(f"[{job.fit_score:>3}] {job.title} - {job.company}"))
            self.stdout.write(f"      {job.location} | {job.role_type} | {', '.join(tags) or 'no level stated'}")
            self.stdout.write(f"      have: {', '.join(job.skills_matched) or '-'}"
                              f"   missing: {', '.join(job.skills_missing) or '-'}")
            self.stdout.write(f"      {job.url}\n")