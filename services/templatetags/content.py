"""Turn plain text typed in the admin into safe HTML: paragraphs, bulleted lists and links."""
import re

from django import template
from django.utils.html import urlize
from django.utils.safestring import mark_safe


register = template.Library()

BULLET = re.compile(r"^\s*[-•*]\s+")


def _inline(text):
    # autoescape=True escapes all text and every generated link.
    return urlize(text, nofollow=True, autoescape=True)


@register.filter
def richtext(value):
    """Blank lines separate blocks; a block whose lines all start with “- ” is a list."""
    blocks = re.split(r"\n\s*\n", str(value or "").replace("\r\n", "\n").strip())
    html = []
    for block in filter(None, (b.strip("\n") for b in blocks)):
        lines = [line for line in block.split("\n") if line.strip()]
        if lines and all(BULLET.match(line) for line in lines):
            items = "".join(f"<li>{_inline(BULLET.sub('', line))}</li>" for line in lines)
            html.append(f"<ul>{items}</ul>")
        else:
            html.append("<p>" + "<br>".join(_inline(line.strip()) for line in lines) + "</p>")
    return mark_safe("\n".join(html))
