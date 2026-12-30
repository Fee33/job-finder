from django.db import models

class JobPosting(models.Model):
    STATUS_CHOICES = [
        ("new", "New"),
        ("applied", "Applied"),
        ("skipped", "Skipped"),
        ("closed", "Closed"),
    ]

    source = models.CharField(max_length=20)
    external_id = models.CharField(max_length=1000)
    title = models.CharField(max_length=255)
    company = models.CharField(max_length=255, blank=True)
    location = models.CharField(max_length=255, blank=True)
    description = models.TextField(blank=True)
    url = models.URLField(max_length=1000)
    publisher = models.CharField(max_length=255, blank=True)  # where JSearch found it, e.g. LinkedIn
    salary_min = models.IntegerField(null=True, blank=True)
    salary_max = models.IntegerField(null=True, blank=True)
    posted_at = models.DateTimeField(null=True, blank=True)
    fetched_at = models.DateTimeField(auto_now=True)
    role_type = models.CharField(max_length=30, blank=True, db_index=True)
    is_senior = models.BooleanField(default=False)
    requires_clearance = models.BooleanField(default=False)
    clearance_obtainable = models.BooleanField(default=False)
    is_entry_level = models.BooleanField(default=False)
    is_remote_only = models.BooleanField(default=False)
    min_years = models.IntegerField(null=True, blank=True)
    skills_matched = models.JSONField(default=list, blank=True)
    skills_missing = models.JSONField(default=list, blank=True)
    exclude_reason = models.CharField(max_length=50, blank=True, db_index=True)
    fit_score = models.IntegerField(default=0, db_index=True)
    # JSearch's own reading of the experience requirement, kept so reclassify can reuse it
    hint_min_years = models.IntegerField(null=True, blank=True)
    hint_entry_level = models.BooleanField(default=False)
    # Set by me, never by the classifier: anything but "new" is hidden from top_jobs
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="new", db_index=True)
    status_changed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["source", "external_id"], name="unique_source_job")
        ]

    def __str__(self):
        return f"{self.title} – {self.company}"