"""Redraws the Jamo stats card: how many days old Jamo is, its releases, and a jar filling with visitors.
Run once a day by .github/workflows/stats.yml in the jamolang profile repo. Uses only Python's own library.

stats/template.svg and stats/template_light.svg are drawn ahead of time by make_profiles.py, with the numbers left out:
this script fills them in with the digit shapes in stats/glyphs.json (made from the same font, since GitHub's computers
don't have it). stats/state.json keeps the last numbers, used if GitHub or the visitor counter can't be reached."""
import datetime
import json
import re
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ART = HERE.parent / "art"
BORN = datetime.date(2026, 11, 1)
MILESTONES = [10, 25, 50, 100, 250, 500, 1000, 2500, 5000, 10000, 25000, 50000, 100000, 250000, 500000, 1000000]


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "jamo-stats", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(request, timeout=30) as answer:
        return answer.read().decode("utf-8")


def number_shape(glyphs, size, text, x, y, anchor):
    """The digits of text as one SVG group, using the outlines drawn for this size."""
    shapes = glyphs[size]
    width = sum(shapes[ch]["advance"] for ch in text)
    left = x - (width / 2 if anchor == "middle" else width if anchor == "end" else 0)
    parts = []
    for ch in text:
        parts.append(f'<path transform="translate({left:.1f} {y})" d="{shapes[ch]["d"]}"/>')
        left += shapes[ch]["advance"]
    return "".join(parts)


def with_commas(n):
    return f"{n:,}"


def main():
    glyphs = json.loads((HERE / "glyphs.json").read_text(encoding="utf-8"))
    state_path = HERE / "state.json"
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {"visitors": 0, "releases": 0}

    releases = state["releases"]
    try:
        releases = len(json.loads(fetch("https://api.github.com/repos/jamolang/jamo/releases?per_page=100")))
    except (OSError, ValueError):
        pass
    visitors = state["visitors"]
    try:
        counted = re.findall(r">(\d[\d,]*)</text>", fetch("https://komarev.com/ghpvc/?username=jamolang&style=flat"))
        if counted:
            visitors = int(counted[-1].replace(",", ""))
    except (OSError, ValueError):
        pass
    state["visitors"] = visitors
    state["releases"] = releases

    today = datetime.datetime.now(datetime.UTC).date()
    days = (today - BORN).days
    birthday = today.month == BORN.month and today.day == BORN.day and today.year > BORN.year
    goal = next((m for m in MILESTONES if m > visitors), visitors + 1)
    level = min(1.0, visitors / goal)

    for template, out in [("template.svg", "stats.svg"), ("template_light.svg", "stats_light.svg")]:
        page = (HERE / template).read_text(encoding="utf-8")
        page = page.replace("<!--DAYS-->", number_shape(glyphs, "big", str(days), 210, 150, "middle"))
        page = page.replace("<!--RELEASES-->", number_shape(glyphs, "big", str(releases), 470, 150, "middle"))
        page = page.replace("<!--VISITORS-->", number_shape(glyphs, "big", with_commas(visitors), 960, 150, "end"))
        page = page.replace("<!--GOAL-->", number_shape(glyphs, "small", with_commas(goal), 1070, 238, "start"))
        page = page.replace("JAMLEVEL", f"{level:.3f}")
        page = page.replace("CAKESHOWN", "inline" if birthday else "none")
        (ART / out).write_text(page, encoding="utf-8", newline="\n")
    state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    print(f"{days} days, {releases} releases, {visitors} visitors (next jar at {goal})")


if __name__ == "__main__":
    main()
