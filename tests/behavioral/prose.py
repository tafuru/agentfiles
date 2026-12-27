"""Keep Markdown examples and identifier fragments out of exercise evidence."""
import re

# Detect code before stripping list markers or collapsing whitespace.
LIST_MARKER = r" {0,3}(?:[-*+•]|\d{1,9}[.)])"
INDENTED = re.compile(r"^(?: {4}| {0,3}\t|" + LIST_MARKER + r"(?: {5}| {0,4}\t)).*\S", re.M)


def emphasis(text):
    """Unwrap balanced emphasis around complete words or references only."""
    return re.sub(r"(?<![\w/#.-])(\*{1,2})([^*\n]+)\1(?![\w/#-])", r"\2", text)
