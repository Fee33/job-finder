from django import template

register = template.Library()

LABELS = {"it_support": "IT support", "qa_testing": "QA / testing"}


@register.filter
def pretty(value):
    """data_analyst -> Data analyst"""
    value = str(value or "")
    return LABELS.get(value, value.replace("_", " ").capitalize())


@register.filter
def get_item(mapping, key):
    """Dictionary lookup for keys with spaces: {{ row|get_item:"DC area" }}"""
    return mapping.get(key, "")
