from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from jobs.dedupe import duplicate_key
from jobs.models import JobPosting

STATUSES = [choice for choice, _ in JobPosting.STATUS_CHOICES]


class Command(BaseCommand):
    help = "Mark jobs by id as applied, skipped, closed or new. Copies in other cities get the same status."

    def add_arguments(self, parser):
        parser.add_argument("status", choices=STATUSES)
        parser.add_argument("ids", nargs="+", type=int)

    def handle(self, *args, status, ids, **opts):
        now = timezone.now()
        for job_id in ids:
            try:
                job = JobPosting.objects.get(pk=job_id)
            except JobPosting.DoesNotExist:
                raise CommandError(f"No job with id {job_id}")
            key = duplicate_key(job.company, job.title)
            copies = [j for j in JobPosting.objects.filter(company__iexact=job.company)
                      if duplicate_key(j.company, j.title) == key]
            for copy in copies:
                copy.status = status
                copy.status_changed_at = now
            JobPosting.objects.bulk_update(copies, ["status", "status_changed_at"])
            extra = f" (+{len(copies) - 1} copies)" if len(copies) > 1 else ""
            self.stdout.write(self.style.SUCCESS(f"#{job_id} {job.title} - {job.company}: {status}{extra}"))
