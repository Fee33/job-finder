from django.core.management.base import BaseCommand
from jobs.models import JobPosting
from jobs.classify import classify, CLASSIFIED_FIELDS


class Command(BaseCommand):
    help = "Re-run the classifier on every saved job (run after editing jobs/profile.py)"

    def handle(self, *args, **opts):
        jobs = list(JobPosting.objects.all())
        for job in jobs:
            for field, value in classify(job.title, job.description, job.location,
                                         min_years_hint=job.hint_min_years,
                                         entry_level_hint=job.hint_entry_level).items():
                setattr(job, field, value)
        JobPosting.objects.bulk_update(jobs, CLASSIFIED_FIELDS, batch_size=500)
        kept = sum(1 for j in jobs if not j.exclude_reason)
        self.stdout.write(self.style.SUCCESS(f"Reclassified {len(jobs)} jobs, {kept} passed the hard filters"))
