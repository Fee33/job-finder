from django.contrib import admin
from .models import JobPosting
from . import profile


class FitFilter(admin.SimpleListFilter):
    title = "fit"
    parameter_name = "fit"

    def lookups(self, request, model_admin):
        return [
            ("apply", f"Worth applying ({profile.APPLY_THRESHOLD}+)"),
            ("maybe", "Passed filters, lower score"),
            ("excluded", "Excluded"),
        ]

    def queryset(self, request, queryset):
        if self.value() == "apply":
            return queryset.filter(exclude_reason="", fit_score__gte=profile.APPLY_THRESHOLD)
        if self.value() == "maybe":
            return queryset.filter(exclude_reason="", fit_score__lt=profile.APPLY_THRESHOLD)
        if self.value() == "excluded":
            return queryset.exclude(exclude_reason="")
        return queryset


@admin.register(JobPosting)
class JobPostingAdmin(admin.ModelAdmin):
    list_display = ("fit_score", "title", "company", "location", "role_type", "is_entry_level",
                    "min_years", "exclude_reason", "posted_at")
    list_display_links = ("title",)
    list_filter = (FitFilter, "role_type", "is_entry_level", "clearance_obtainable", "exclude_reason", "source")
    search_fields = ("title", "company", "description")
    ordering = ("-fit_score", "-posted_at")