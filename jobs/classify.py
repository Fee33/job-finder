import re

SENIOR = re.compile(
    r"\b(senior|sr\.?|lead|principal|staff|manager|director|architect|head|vp|svp|vice president|sme|expert|experienced|mid)\b", re.I
)
CLEARANCE = re.compile(
    r"\b(ts/sci|top secret|secret clearance|active clearance|clearance required|polygraph)\b", re.I
)

# Order matters: first match wins
ROLE_PATTERNS = [
    ("qa_testing", r"\b(qa|quality assurance|tester|test automation|test engineer)\b"),
    ("data_analyst", r"\b(data|bi|business intelligence|reporting|analytics|tableau|power bi)\b.*\banalyst\b|\bsql developer\b|\bdata engineer\b"),
    ("business_analyst", r"\b(business|systems)\s+analyst\b"),
    ("analyst_programs", r"\b(technology|operations)\s+analyst\b"),
    ("consulting", r"\b(technical|associate|implementation|it|solutions)\s+consultant\b"),
    ("it_support", r"\b(help ?desk|it support|desktop support|service desk|it tech|technical support|application support|support engineer|support specialist|tier (1|i))\b"),
    ("software_engineer", r"\b(software|python|java|full[- ]?stack|back[- ]?end|front[- ]?end|web|application|ui/ux)\s+(engineer|developer)\b|\bsoftware\b.*\b(engineer|engineering|developer)\b"),
]
def classify(title, description=""):
    role_type = "other"
    for name, pattern in ROLE_PATTERNS:
        if re.search(pattern, title, re.I):
            role_type = name
            break
    return {
        "role_type": role_type,
        "is_senior": bool(SENIOR.search(title)),
        "requires_clearance": bool(CLEARANCE.search(f"{title} {description}")),
    }