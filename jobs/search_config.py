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
    "max_days_old": 30,
    "sort_by": "date",
    # ~25 miles around each city, so far-off "Virginia" matches drop out
    "distance": 40,
    # Drop senior postings before they count against the result total
    "what_exclude": "senior sr lead principal staff manager director architect",
}