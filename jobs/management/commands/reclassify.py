from django.core.management.base import BaseCommand
from jobs.models import JobPosting
from jobs.classify import classify

class Command(BaseCommand):
    help = "Re-run the classifier on every saved job"

    def handle(self, *args, **opts):
        jobs = list(JobPosting.objects.all())
        for job in jobs:
            for field, value in classify(job.title, job.description).items():
                setattr(job, field, value)
        JobPosting.objects.bulk_update(jobs, ["role_type", "is_senior", "requires_clearance"])
        self.stdout.write(self.style.SUCCESS(f"Reclassified {len(jobs)} jobs"))