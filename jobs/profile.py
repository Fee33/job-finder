"""
What I bring and what I'm looking for. The classifier scores every posting
against this file, so update it whenever the resume changes.
"""

# Skills on my resume. Each key is the label shown in results; the list holds
# regex patterns that count as a mention of it in a posting.
MY_SKILLS = {
    "Python": [r"\bpython\b"],
    "Java": [r"\bjava\b(?!\s*script)"],
    "SQL": [r"\bsql\b", r"\bmysql\b", r"\bpostgres(ql)?\b", r"\bt-sql\b"],
    "JavaScript": [r"\bjavascript\b", r"\bjs\b"],
    "HTML/CSS": [r"\bhtml5?\b", r"\bcss3?\b"],
    "PHP": [r"\bphp\b"],
    "C++": [r"\bc\+\+"],
    "Git": [r"\bgit\b", r"\bgithub\b"],
    "Linux": [r"\blinux\b", r"\bunix\b"],
    "REST APIs": [r"\brest(ful)?\b", r"\bapis?\b"],
    "Power BI": [r"\bpower ?bi\b"],
    "Tableau": [r"\btableau\b"],
    "pandas": [r"\bpandas\b"],
    "Django": [r"\bdjango\b"],
}

# Skills postings often require that I don't have yet. Each one found lowers
# the score a little; it never excludes a job on its own.
GAP_SKILLS = {
    "C#/.NET": [r"\bc#", r"\.net\b"],
    "AWS": [r"\baws\b"],
    "Azure": [r"\bazure\b"],
    "React": [r"\breact(\.js)?\b"],
    "Angular": [r"\bangular\b"],
    "Docker/Kubernetes": [r"\bdocker\b", r"\bkubernetes\b"],
    "Salesforce": [r"\bsalesforce\b"],
    "SAP": [r"\bsap\b"],
    "COBOL/mainframe": [r"\bcobol\b", r"\bmainframe\b"],
}

# Hard limits: a posting that breaks one is excluded, with the reason saved.
MAX_YEARS_REQUIRED = 2          # "3+ years required" is out
# not interested in cyber, systems/DevOps, or analyst jobs outside tech (HR, finance, sales...)
EXCLUDED_ROLE_TYPES = {"security", "infrastructure", "non_tech"}
ALLOW_REMOTE_ONLY = False       # want hybrid or on-site

# Places that count as Richmond or DC, matched against the posting's location.
PREFERRED_LOCATIONS = [
    "richmond", "glen allen", "henrico", "chesterfield", "midlothian", "mechanicsville",
    "short pump", "washington", "district of columbia", "arlington", "alexandria",
    "mclean", "tysons", "reston", "herndon", "fairfax", "falls church", "vienna",
    "chantilly", "bethesda", "silver spring", "rockville",
]

# Score at or above this counts as "worth applying" in the admin and top_jobs.
APPLY_THRESHOLD = 60

# Only show postings this new. Older ones are usually flooded or already filled.
MAX_POSTING_AGE_DAYS = 14

# Companies to never show, e.g. staffing vendors whose posts list every keyword.
# Matched against the company name, case ignored. Example: ["Yochana", "Inherent Technologies"]
SKIP_COMPANIES = []
