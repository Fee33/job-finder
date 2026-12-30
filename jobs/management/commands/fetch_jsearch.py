import os

import requests
from django.core.management.base import BaseCommand, CommandError

from jobs.classify import classify
from jobs.jsearch import parse_result
from jobs.models import JobPosting
from jobs.search_config import JSEARCH_DEFAULTS, JSEARCH_LOCATIONS, JSEARCH_QUERIES

URL = "https://jsearch.p.rapidapi.com/search-v2"


def extract_jobs(body):
    """search-v2 may return the list directly under "data" or inside it under "jobs"."""
    data = body.get("data") or []
    if isinstance(data, dict):
        data = data.get("jobs") or data.get("data") or []
    return data


class Command(BaseCommand):
    help = "Fetch entry-level jobs with full descriptions from JSearch (Google for Jobs)"

    def add_arguments(self, parser):
        parser.add_argument("--max-requests", type=int, default=16,
                            help="Stop after this many API requests (free plan: 200 a month)")
        parser.add_argument("--dry-run", action="store_true", help="Show the searches without calling the API")

    def handle(self, *args, max_requests, dry_run, **opts):
        key = os.getenv("JSEARCH_API_KEY")
        if not key and not dry_run:
            raise CommandError("Add JSEARCH_API_KEY=your-rapidapi-key to .env")

        searches = [(q, where) for q in JSEARCH_QUERIES for where in JSEARCH_LOCATIONS][:max_requests]
        cost = len(searches) * JSEARCH_DEFAULTS["num_pages"]
        self.stdout.write(f"{len(searches)} searches, {cost} requests")
        if dry_run:
            for q, where in searches:
                self.stdout.write(f"  {q} in {where}")
            return

        created_total = 0
        for q, where in searches:
            resp = requests.get(
                URL,
                headers={"X-RapidAPI-Key": key, "X-RapidAPI-Host": "jsearch.p.rapidapi.com"},
                params={"query": f"{q} in {where}", **JSEARCH_DEFAULTS},
                timeout=30,
            )
            if resp.status_code == 429:
                self.stdout.write(self.style.WARNING("Monthly request limit reached; stopping."))
                break
            if resp.status_code != 200:
                raise CommandError(f"JSearch returned {resp.status_code}: {resp.text[:300]}")
            results = extract_jobs(resp.json())
            for r in results:
                fields = parse_result(r)
                external_id = fields.pop("external_id")
                labels = classify(fields["title"], fields["description"], fields["location"],
                                  min_years_hint=fields["hint_min_years"],
                                  entry_level_hint=fields["hint_entry_level"])
                _, created = JobPosting.objects.update_or_create(
                    source="jsearch", external_id=external_id, defaults={**fields, **labels},
                )
                created_total += created
            self.stdout.write(f"{q} / {where}: {len(results)}")
        self.stdout.write(self.style.SUCCESS(f"New postings saved: {created_total}"))