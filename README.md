# Job Finder

![tests](https://github.com/Fee33/job-finder/actions/workflows/tests.yml/badge.svg)

A Django + PostgreSQL tool that pulls entry-level job postings from two job APIs, filters out the ones I can't realistically get, and ranks the rest by how well they fit my resume.

A typical run brings in around **1,500 postings** across Richmond, VA and Washington, DC, and narrows them to a short list of **10–30 new matches** worth checking, with duplicates merged and jobs I've already handled hidden.

## Why I built it

Job boards return hundreds of results for "software engineer", most of them senior roles, jobs that need an active security clearance, or postings that list "junior" but ask for 3+ years. Reading every one by hand wasted hours. Job Finder does that first pass automatically, so I only review postings I have a real chance at.

## How it works

```mermaid
flowchart LR
    A[Adzuna API] --> C[Classify]
    B[JSearch API<br/>Google for Jobs] --> C
    C --> D[Hard filters]
    D --> E[Fit score 0-100]
    E --> F[Merge duplicates]
    F --> G[top_jobs list]
    G --> H[Mark applied / skipped / closed]
```

1. **Fetch.** `fetch_adzuna` and `fetch_jsearch` call each API with a set of role searches for each city and save every posting to PostgreSQL. Re-fetching updates existing rows rather than creating duplicates.
2. **Classify.** A rule-based classifier reads each title and description and records:
   - the role type (software engineer, data analyst, business analyst, IT support, ...)
   - seniority from the title (Senior, Lead, Level III, ...)
   - years of experience required, parsed from phrases like "3+ years of experience" or "at least five years", ignoring years offered in place of a degree
   - clearance status: an active clearance required vs. one the employer will sponsor
   - remote-only postings, entry-level signals, and which of my skills the posting mentions
3. **Filter.** A posting is excluded, with the reason saved, if it has a senior title, needs more than 2 years of experience, requires an existing clearance, is a cybersecurity, infrastructure or non-tech role, or is remote-only.
4. **Score.** Remaining postings get a 0–100 fit score. Entry-level signals count most, then matching skills, preferred location (Richmond or DC area) and experience required. Skills I don't have yet lower the score slightly.
5. **Merge duplicates.** The same job listed in several cities, or by both APIs, shows up once. If any copy's full description reveals a dealbreaker, every copy is hidden.
6. **Review.** The **Matches** page (or `top_jobs` in the terminal) lists the best new matches. After checking a job on the company's site, I mark it applied, skipped or closed so it never appears again.

All of my preferences (skills, location, experience limit, excluded role types) live in one file, [`jobs/profile.py`](jobs/profile.py). After editing it, `reclassify` rescores every saved job.

## Web dashboard

Run `python manage.py runserver` and open http://127.0.0.1:8000/.

- **Matches:** new jobs as cards with fit score, skills I have and am missing, salary and posting age. Filter by role, minimum score and posting age; mark each job **Applied**, **Skip** or **Closed**; export the current list to CSV.
- **Market insights:** analysis of every posting collected so far:
  - **Skill demand:** the share of non-senior tech postings that mention each skill, split into skills on my resume and skills I don't have yet. This is what decides what I learn next.
  - **Why postings get filtered out**, by hard filter
  - **Existing-clearance rate** in the DC area vs. the Richmond area
  - **Postings by role and area**, and **new postings per day**
  - **Posted salary by role** (median and middle 50%) and a **source comparison** of the two APIs

The insights come from Django ORM aggregations in [`jobs/analytics.py`](jobs/analytics.py). The same analysis is written as plain PostgreSQL in [`analysis/queries.sql`](analysis/queries.sql) (CTEs, `FILTER` clauses, `percentile_cont`, regex matching) and can be run directly with `psql job_finder -f analysis/queries.sql`.

![Matches](docs/matches.png)

![Market insights](docs/insights.png)

## Sample terminal output

```
$ python manage.py top_jobs
1676 saved, 1138 excluded, 986 already handled, 11 new jobs scored 60+ in the last 14 days
  excluded  632  senior title
  excluded  195  active clearance
  excluded  141  not a tech role
  ...

#1929 [ 92] Software Engineer/AI Developer - Brillient Corporation
      Reston, VA | software_engineer | posted 1d ago, LinkedIn, entry-level
      have: Python, Git, REST APIs   missing: -
```

## Tech stack

- **Python, Django** (models, ORM aggregation, views, templates, forms, management commands)
- **PostgreSQL** and raw SQL analysis queries
- **Chart.js** for the insights charts
- **REST APIs:** [Adzuna](https://developer.adzuna.com/) and [JSearch](https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch) (Google for Jobs)
- **Docker** and Docker Compose
- **Testing:** Django's test runner. On every push, GitHub Actions runs the tests against PostgreSQL, then builds the Docker image, starts both containers and checks the app responds

## Run with Docker

The quickest way to run it. Requires [Docker Desktop](https://www.docker.com/products/docker-desktop/).

```bash
git clone https://github.com/Fee33/job-finder.git
cd job-finder
cp .env.example .env        # add your API keys
docker compose up --build
```

Then open http://localhost:8000. Compose starts the app and its own PostgreSQL database, applies migrations, and keeps saved jobs in a volume between restarts. Run commands inside the app container with `docker compose exec`:

```bash
docker compose exec web python manage.py fetch_adzuna
docker compose exec web python manage.py top_jobs
docker compose exec web python manage.py test jobs
```

## Local setup (without Docker)

Requires Python 3.12+ and PostgreSQL.

```bash
git clone https://github.com/Fee33/job-finder.git
cd job-finder
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

createdb job_finder
cp .env.example .env        # then fill in your own keys
python manage.py migrate
```

## Usage

```bash
python manage.py fetch_adzuna          # pull postings from Adzuna
python manage.py fetch_jsearch         # pull postings with full descriptions from JSearch
python manage.py top_jobs              # list the best new matches

python manage.py top_jobs --role data_analyst --min-score 70 --days 7
python manage.py mark applied 1929     # hide a job (and its copies) from future lists
python manage.py reclassify            # rescore everything after editing jobs/profile.py
python manage.py runserver             # dashboard at http://127.0.0.1:8000/, admin at /admin/
```

JSearch's free plan allows 200 requests a month. `fetch_jsearch --dry-run` shows the searches it would run, and `--max-requests` caps a run.

## Tests

```bash
python manage.py test jobs
```

The tests cover experience-year parsing, clearance detection, role classification, scoring, duplicate detection, JSearch response parsing, the dashboard pages and buttons, CSV export and every insights aggregation.
