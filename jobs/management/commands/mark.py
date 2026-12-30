from django.core.management.base import BaseCommand, CommandError

from jobs.models import JobPosting
from jobs.selectors import set_status

STATUSES = [choice for choice, _ in JobPosting.STATUS_CHOICES]


class Command(BaseCommand):
    help = "Mark jobs by id as applied, skipped, closed or new. Copies in other cities get the same status."

    def add_arguments(self, parser):
        parser.add_argument("status", choices=STATUSES)
        parser.add_argument("ids", nargs="+", type=int)

    def handle(self, *args, status, ids, **opts):
        for job_id in ids:
            try:
                job = JobPosting.objects.get(pk=job_id)
            except JobPosting.DoesNotExist:
                raise CommandError(f"No job with id {job_id}")
            changed = set_status(job, status)
            extra = f" (+{changed - 1} copies)" if changed > 1 else ""
            self.stdout.write(self.style.SUCCESS(f"#{job_id} {job.title} - {job.company}: {status}{extra}"))
