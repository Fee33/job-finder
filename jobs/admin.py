from django.contrib import admin
from .models import JobPosting

@admin.register(JobPosting)
class JobPostingAdmin(admin.ModelAdmin):
    list_display = ("title", "company", "location", "role_type", "is_senior", "requires_clearance", "posted_at")
    list_filter = ("role_type", "is_senior", "requires_clearance", "source")
    search_fields = ("title", "company", "description")