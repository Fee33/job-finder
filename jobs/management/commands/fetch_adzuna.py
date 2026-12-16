import os, requests
from django.core.management.base import BaseCommand
from django.utils.dateparse import parse_datetime
from jobs.models import JobPosting
from jobs.search_config import ROLE_QUERIES, LOCATIONS, ADZUNA_DEFAULTS
from jobs.classify import classify

class Command(BaseCommand):
    help = "Fetch jobs from Adzuna"

    def handle(self, *args, **opts):
        created_total = 0
        for role, queries in ROLE_QUERIES.items():
            for what in queries:
                for where in LOCATIONS:
                    resp = requests.get(
                        "https://api.adzuna.com/v1/api/jobs/us/search/1",
                        params={
                            "app_id": os.getenv("ADZUNA_APP_ID"),
                            "app_key": os.getenv("ADZUNA_APP_KEY"),
                            # Match the query against the title only. Plain "what"
                            # matches any word anywhere in the posting.
                            "title_only": what,
                            "where": where,
                            **ADZUNA_DEFAULTS,
                        },
                        timeout=15,
                    )
                    resp.raise_for_status()
                    results = resp.json().get("results", [])
                    for r in results:
                        title = r.get("title", "")
                        description = r.get("description", "")
                        location = r.get("location", {}).get("display_name", "")
                        _, created = JobPosting.objects.update_or_create(
                            source="adzuna",
                            external_id=str(r["id"]),
                            defaults={
                                "title": title,
                                "company": r.get("company", {}).get("display_name", ""),
                                "location": location,
                                "description": description,
                                "url": r.get("redirect_url", ""),
                                "salary_min": r.get("salary_min"),
                                "salary_max": r.get("salary_max"),
                                "posted_at": parse_datetime(r["created"]) if r.get("created") else None,
                                **classify(title, description, location),
                            },
                        )
                        created_total += created
                    self.stdout.write(f"{what} / {where}: {len(results)}")
        self.stdout.write(self.style.SUCCESS(f"New postings saved: {created_total}"))