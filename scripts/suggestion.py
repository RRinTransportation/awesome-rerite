"""Turn a structured issue into a reviewable README patch; never execute issue text."""
import html
import json
import os
import re
import sys
import unicodedata
from pathlib import Path
from urllib.parse import urlsplit

SECTIONS = {
    "Network & OD Data", "Tooling & Workflows", "Research Benchmarks",
    "Benchmarks & Toolkits", "Datasets", "Vehicle Trajectory Data",
    "Urban Traffic Data", "Freeway Traffic Control", "Urban Traffic Control",
    "Sensor Network", "Traffic Simulation", "Spatio-Temporal Data and Modeling",
    "Road Safety", "Mobility Services", "Optimization",
    "Generative & Tutorial Resources", "Traffic Prediction via Deep Learning",
    "Data Standards in Transportation", "Notable Figures in Transportation",
    "Miscellaneous",
}

def fail(message):
    raise ValueError(message)

def plain(value, limit):
    value = value.strip()
    if not value or len(value) > limit or any(unicodedata.category(c).startswith("C") for c in value):
        fail("Fields must be short single-line plain text without control characters")
    return value

def escape(value):
    value = html.escape(value, quote=False)
    return re.sub(r"([\\`*_{}\[\]()#+.!|@~$^])", r"\\\1", value)

def patch(body, readme):
    parts = re.split(r"(?m)^### (.+)\s*$", body)
    names = parts[1::2]
    expected = ["Resource name", "Resource URL", "Section", "Description", "Before submitting"]
    if names != expected:
        fail("Issue does not match the structured resource form")
    fields = dict(zip(names, parts[2::2]))
    name = plain(fields["Resource name"], 120)
    url = plain(fields["Resource URL"], 2048)
    section = plain(fields["Section"], 100)
    description = plain(fields["Description"], 300)
    if section not in SECTIONS or "[x]" not in fields["Before submitting"].lower():
        fail("Select a supported section and confirm the duplicate search")
    if not url.isascii() or re.search(r"""[\s<>"'\\`]""", url):
        fail("URL contains unsupported characters")
    parsed = urlsplit(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password:
        fail("Use an HTTP(S) URL without credentials")
    if url.casefold() in readme.casefold():
        fail("This URL already appears in the list")
    heading = re.compile(r"(?m)^#{2,3} " + re.escape(section) + r"$")
    matches = list(heading.finditer(readme))
    if len(matches) != 1:
        fail("Selected section is missing or ambiguous")
    entry = f"\n- **[{escape(name)}](<{url}>)** — {escape(description)}\n"
    pos = matches[0].end()
    return readme[:pos] + entry + readme[pos:]

def main():
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    issue = event["issue"]
    if issue.get("state") != "open" or not issue.get("title", "").startswith("Resource suggestion:"):
        return
    readme = Path("README.md")
    try:
        result = patch(issue.get("body") or "", readme.read_text())
    except (ValueError, KeyError) as exc:
        print(f"Suggestion needs manual review: {exc}", file=sys.stderr)
        return
    readme.write_text(result)
    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        output.write("ready=true\n")

if __name__ == "__main__":
    main()
