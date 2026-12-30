ROLE_QUERIES = {
    "software_engineer": [
        "software engineer", "software developer", "python developer", "java developer",
        "associate software engineer", "application developer", "web developer",
    ],
    "data_analyst": [
        "data analyst", "business intelligence analyst", "reporting analyst",
        "SQL developer", "data engineer",
    ],
    "business_analyst": ["business analyst", "systems analyst"],
    "it_support": [
        "help desk", "IT support", "desktop support",
        "technical support engineer", "application support analyst",
    ],
    "consulting": ["technical consultant", "associate consultant", "implementation consultant"],
    "analyst_programs": ["technology analyst", "operations analyst"],
}
LOCATIONS = ["Richmond, VA", "Washington, DC"]

ADZUNA_DEFAULTS = {
    "results_per_page": 50,
    "max_days_old": 14,
    "sort_by": "date",
    # ~25 miles around each city, so far-off "Virginia" matches drop out
    "distance": 40,
}
# JSearch (Google for Jobs) costs 1 request per page of 10 results, and the free plan
# allows 200 a month. 8 searches x 2 cities = 16 requests a run, about 12 runs a month.
JSEARCH_QUERIES = [
    "junior software engineer", "software developer", "associate software engineer",
    "junior python developer", "junior java developer", "data analyst",
    "business analyst", "entry level developer",
]
JSEARCH_LOCATIONS = ["Richmond, VA", "Washington, DC"]
JSEARCH_DEFAULTS = {
    "date_posted": "week",
    # JSearch's own filter: only jobs that need under 3 years or no experience
    "job_requirements": "under_3_years_experience,no_experience",
    "employment_types": "FULLTIME",
    "country": "us",
    "radius": 40,  # km around the city
    "num_pages": 1,
    "exclude_job_publishers": "ClearanceJobs",
}
