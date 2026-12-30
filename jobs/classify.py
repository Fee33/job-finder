import re

from jobs import profile

SENIOR = re.compile(
    r"\b(senior|sr\.?|lead|principal|staff|manager|director|architect|head|vp|svp|vice president|sme|expert|experienced|mid)\b", re.I
)
# Level III and up in a title ("Analyst III", "Engineer 4") means years of experience.
HIGH_LEVEL = re.compile(r"\b(III|IV|V|[3-5])\s*$|\b(III|IV)\b")
# Level II is a stretch for a new grad but not impossible.
LEVEL_TWO = re.compile(r"\b(II|2)\s*$|\bII\b")

ENTRY_LEVEL = re.compile(
    r"\b(entry[- ]level|new grad(uate)?s?|recent (college )?grad(uate)?s?|university grad(uate)?|"
    r"early[- ]career|graduate program|analyst program|associate program|rotational|junior|jr\.?|"
    r"apprentice(ship)?|no (prior )?experience (required|necessary)|0\s*(-|–|to)\s*[12]\+?\s*years?)\b",
    re.I,
)
# "Software Engineer I" / "Data Analyst 1" (case-sensitive so the word "I" isn't matched)
LEVEL_ONE = re.compile(r"\b(I|1)\s*$")

CLEARANCE_MENTION = re.compile(
    r"(ts/sci|top secret|secret clearance|security clearance|public trust|polygraph|clearance)", re.I
)
CLEARANCE_OBTAINABLE = re.compile(
    r"(ability to obtain|able to obtain|eligib\w* (to obtain|for)|obtain and maintain|willing(ness)? to obtain|"
    r"sponsor)", re.I
)
CLEARANCE_ACTIVE = re.compile(
    r"(active|current|existing|must (have|hold|possess)|required|ts/sci|polygraph|top secret)", re.I
)

REMOTE_ONLY = re.compile(r"\b(fully remote|100% remote|remote[- ]only|remote position|work from home)\b", re.I)
HYBRID_OR_ONSITE = re.compile(r"\b(hybrid|on[- ]?site|in[- ]office|in office)\b", re.I)

NUM_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
}
_NUM = r"(\d{1,2}|" + "|".join(NUM_WORDS) + r")"
YEARS = re.compile(
    _NUM + r"\s*(\+|plus)?\s*(?:(?:-|–|to)\s*" + _NUM + r"\s*\+?\s*)?(?:years?|yrs?)\b([^.;\n]{0,60})",
    re.I,
)
IN_LIEU = re.compile(r"(in lieu|equivalent|instead of|substitut|or a bachelor|or bachelor)", re.I)

# Order matters: first match wins. Security and infrastructure come first so
# they get excluded even when the title also says "analyst" or "engineer".
ROLE_PATTERNS = [
    ("non_tech", r"\b(hr|human resources|payroll|financial|finance|accounting|accounts (payable|receivable)|"
                 r"procurement|purchasing|marketing|sales|recruit\w*|talent acquisition|benefits|"
                 r"supply chain|logistics|budget)\b"),
    ("security", r"\b(cyber\w*|security(?! clearance)|soc analyst|information assurance|penetration|infosec|grc)\b"),
    ("infrastructure", r"\b(devops|site reliability|sre|infrastructure|network (engineer|administrator|technician)|"
                       r"systems? (administrator|engineer)|sysadmin|cloud engineer|platform engineer)\b"),
    ("qa_testing", r"\b(qa|quality assurance|tester|test automation|test engineer)\b"),
    ("data_analyst", r"\b(data|bi|business intelligence|reporting|analytics|tableau|power bi)\b.*\banalyst\b|\bsql developer\b|\bdata engineer\b"),
    ("business_analyst", r"\b(business|systems)\s+analyst\b"),
    ("analyst_programs", r"\b(technology|operations)\s+analyst\b"),
    ("consulting", r"\b(technical|associate|implementation|it|solutions)\s+consultant\b"),
    ("it_support", r"\b(help ?desk|it support|desktop support|service desk|it tech|technical support|application support|support engineer|support specialist|tier (1|i))\b"),
    ("software_engineer", r"\b(software|python|java|full[- ]?stack|back[- ]?end|front[- ]?end|web|application|ui/ux)\s+(engineer|developer)\b|\bsoftware\b.*\b(engineer|engineering|developer)\b"),
]


def _to_int(token):
    token = token.lower()
    return NUM_WORDS[token] if token in NUM_WORDS else int(token)


def min_years_required(text):
    """Largest 'N years of experience' minimum in the text, or None if none is stated.

    Mentions that are an alternative to a degree ("4 years in lieu of a degree")
    are skipped, since a CS degree already covers them.
    """
    found = []
    for m in YEARS.finditer(text):
        low, tail = m.group(1), m.group(4) or ""
        context = text[max(0, m.start() - 40):m.end()]
        if "experience" not in tail.lower() and "experience" not in context.lower():
            continue
        if IN_LIEU.search(context) or IN_LIEU.search(tail):
            continue
        years = _to_int(low)
        if years <= 15:
            found.append(years)
    return max(found) if found else None


def clearance_status(text):
    """'active' if a clearance must already be held, 'obtainable' if they'll sponsor it, else ''."""
    status = ""
    for m in CLEARANCE_MENTION.finditer(text):
        window = text[max(0, m.start() - 80):m.end() + 40]
        if CLEARANCE_OBTAINABLE.search(window):
            status = status or "obtainable"
        elif CLEARANCE_ACTIVE.search(window):
            return "active"
    return status


def _matches(groups, text):
    return [label for label, patterns in groups.items()
            if any(re.search(p, text, re.I) for p in patterns)]


def is_preferred_location(location):
    loc = location.lower()
    return any(place in loc for place in profile.PREFERRED_LOCATIONS)


def classify(title, description="", location="", min_years_hint=None, entry_level_hint=False):
    text = f"{title}\n{description}"
    title_clean = title.strip()

    role_type = "other"
    for name, pattern in ROLE_PATTERNS:
        if re.search(pattern, title, re.I):
            role_type = name
            break

    is_senior = bool(SENIOR.search(title) or HIGH_LEVEL.search(title_clean))
    level_two = bool(LEVEL_TWO.search(title_clean)) and not is_senior
    is_entry_level = bool(ENTRY_LEVEL.search(text) or LEVEL_ONE.search(title_clean) or entry_level_hint)
    min_years = min_years_required(description)
    if min_years is None:
        min_years = min_years_hint
    clearance = clearance_status(text)
    if re.search(r"\bcleared\b", title, re.I):  # "Cleared Java Developer" = must already hold one
        clearance = "active"
    is_remote_only = bool(
        (REMOTE_ONLY.search(text) or re.search(r"\bremote\b", f"{title} {location}", re.I))
        and not HYBRID_OR_ONSITE.search(text)
    )
    skills = _matches(profile.MY_SKILLS, text)
    gaps = _matches(profile.GAP_SKILLS, text)

    # Hard filters: first reason wins.
    reason = ""
    if is_senior:
        reason = "senior title"
    elif min_years is not None and min_years > profile.MAX_YEARS_REQUIRED:
        reason = f"needs {min_years}+ yrs"
    elif clearance == "active":
        reason = "active clearance"
    elif role_type in profile.EXCLUDED_ROLE_TYPES:
        reason = f"{role_type} role"
    elif is_remote_only and not profile.ALLOW_REMOTE_ONLY:
        reason = "remote only"
    elif role_type == "other" and not skills:
        reason = "not a tech role"

    # Soft score, 0-100. Only meaningful for jobs that weren't excluded.
    # Entry-level signals count most: a posting that lists all my skills but no level
    # is usually looking for experience, so it shouldn't outrank a real junior role.
    score = 50
    score += min(4 * len(skills), 20)
    score -= min(3 * len(gaps), 15)
    if is_entry_level:
        score += 20
    elif min_years is None:
        score -= 10
    if min_years is not None and min_years <= 1:
        score += 10
    if level_two:
        score -= 10
    if role_type == "other":
        score -= 15
    if is_preferred_location(location):
        score += 10
    score = max(0, min(100, score)) if not reason else 0

    return {
        "role_type": role_type,
        "is_senior": is_senior,
        "requires_clearance": clearance == "active",
        "clearance_obtainable": clearance == "obtainable",
        "is_entry_level": is_entry_level,
        "is_remote_only": is_remote_only,
        "min_years": min_years,
        "skills_matched": skills,
        "skills_missing": gaps,
        "exclude_reason": reason,
        "fit_score": score,
    }


# Every field classify() sets, for bulk_update in the reclassify command.
CLASSIFIED_FIELDS = [
    "role_type", "is_senior", "requires_clearance", "clearance_obtainable", "is_entry_level",
    "is_remote_only", "min_years", "skills_matched", "skills_missing", "exclude_reason", "fit_score",
]
