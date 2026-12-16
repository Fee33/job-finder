import re

# Req IDs and bracketed notes that differ between copies of the same job,
# e.g. "Junior Java Developer ID101083" or "Data Analyst (Crystal City, VA)"
_NOISE = re.compile(r"\(.*?\)|\[.*?\]|\b(id|req|job)\s*#?\s*\d+\b|\b[a-z]*\d{4,}\b|[^a-z0-9 ]", re.I)


def duplicate_key(company, title):
    """Same company + same cleaned-up title = the same job, whatever city it's listed in."""
    clean_title = " ".join(_NOISE.sub(" ", title.lower()).split())
    clean_company = " ".join(re.sub(r"[^a-z0-9 ]", " ", company.lower()).split())
    return clean_company, clean_title
