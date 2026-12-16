"""Refresh only marked sections of the profile README with public GitHub data."""
import json
import os
import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import Request, urlopen

OWNER = "ArtuursG"
ROOT = Path(__file__).resolve().parents[1]
GROUPS = (
    "01 / Featured applications", "02 / Experiments & learning",
    "03 / Academic archive", "Other public projects",
)
# Display names and editorial descriptions, kept separate from API metadata.
PROJECTS = {
    "meteo": (0, "METEO", "Weather model comparison and visualization", "https://artuursg.github.io/METEO/", "ci.yml"),
    "fantasy-nba": (0, "Fantasy NBA", "Basketball analytics", "https://artuursg.github.io/fantasy-nba/", None),
    "fuel-price": (0, "Fuel Price", "Fuel price tracking", None, None),
    "temp-mail": (0, "Temp Mail", "Disposable email client", "https://artuursg.github.io/temp-mail/", None),
    "python": (1, "Python", "Automation and programming experiments", None, None),
    "running-coach": (1, "Running Coach", "Open-source running coach", None, None),
    "sqlquest": (1, "SQLQuest", "Fork of the open-source SQL learning platform", None, None),
    "codeac": (2, "CodeAC", "C++ programs and frontend practice", None, None),
    "homeworks_coding_c": (2, "HomeWorks_Coding_C", "OOP, STL and programming foundations", None, None),
    "homeworks_web": (2, "HomeWorks_WEB", "HTML, CSS and JavaScript", None, None),
}
TOPICS = {"application": 0, "data": 0, "experiment": 1, "open-source": 1, "academic": 2}

def api(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "artuursg-profile-updater"}
    if token := os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    with urlopen(Request("https://api.github.com" + path, headers=headers), timeout=30) as response:
        return json.load(response)

def pages(path, max_pages=None):
    rows = []
    page = 1
    while max_pages is None or page <= max_pages:
        batch = api(path + ("&" if "?" in path else "?") + f"per_page=100&page={page}")
        if not isinstance(batch, list):
            raise ValueError("Unexpected GitHub response")
        rows.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return rows

def visible(repos):
    return [r for r in repos if r.get("private") is False and r.get("visibility", "public") == "public"
            and r["name"].lower() != OWNER.lower()
            and r.get("owner", {}).get("login", "").lower() == OWNER.lower()]

def md(s):
    # Prevent API-provided descriptions from becoming HTML or Markdown syntax.
    s = str(s).replace("\n", " ").replace("\r", " ").replace("·", "/").strip()
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return re.sub(r"([\\|\[\]*_\x60])", r"\\\1", s)

def summary(repos):
    return (
        "| Public projects | Programming foundations | Specialization |\n"
        "| :---: | :---: | :---: |\n"
        f"| **{len(visible(repos))}** | C / C++ | GIS and SQL |"
    )

def catalog(repos):
    groups = [[] for _ in GROUPS]
    for r in visible(repos):
        key = r["name"].lower()
        url = f"https://github.com/{OWNER}/{r['name']}"
        if key in PROJECTS:
            group, name, desc, live, workflow = PROJECTS[key]
            order = list(PROJECTS).index(key)
        else:
            group = next((TOPICS[t] for t in r.get("topics", []) if t in TOPICS), 1 if r.get("fork") else 3)
            name, desc, live, workflow = r["name"], r.get("description") or "View repository for details.", None, None
            order = 100
        links = []
        if live:
            links.append(f"[Live]({live})")
        if workflow:
            branch = r.get("default_branch", "main")
            links.append(f"[![CI]({url}/actions/workflows/{workflow}/badge.svg?branch={branch})]({url}/actions/workflows/{workflow})")
        suffix = " (archived)" if r.get("archived") else ""
        link = f"[**{md(name)}**]({url}){suffix}"
        groups[group].append((order, name.lower(), link, md(desc), " / ".join(links)))
    blocks = []
    for group_index, (group, items) in enumerate(zip(GROUPS, groups)):
        if not items:
            continue
        lines = [f"## {group}", ""]
        sorted_items = sorted(items)
        if group_index == 1:
            lines.append(" / ".join(item[2] for item in sorted_items))
        elif group_index == 2:
            lines += ["| Repository | Coursework |", "| :--- | :--- |"]
            lines += [f"| {link} | {desc} |" for _, _, link, desc, _ in sorted_items]
        else:
            lines += ["| Project | Focus | Links |", "| :--- | :--- | :--- |"]
            lines += [f"| {link} | {desc} | {links} |" for _, _, link, desc, links in sorted_items]
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks) or "No public projects found."

def activity(repos, events, now):
    repos = visible(repos)
    dates = [now.date() - timedelta(days=i) for i in reversed(range(14))]
    days = Counter()
    for e in events:
        if e.get("public") is not True:
            continue
        day = datetime.fromisoformat(e["created_at"].replace("Z", "+00:00")).date()
        if day in dates:
            days[day] += 1
    languages = len({r.get("language") for r in repos if r.get("language")})
    stars = sum(r.get("stargazers_count", 0) for r in repos)
    # This is public API event activity, not the contributions statistic.
    line = f"**{languages}** primary languages, **{stars}** stars across public projects"
    peak = max(days.values(), default=0)
    for dark in (True, False):
        bg, ink, muted, inactive, active = ("#0d1117", "#e6edf3", "#8b949e", "#21262d", "#58a6ff") if dark else ("#ffffff", "#24292f", "#57606a", "#eaeef2", "#0969da")
        bars = "".join(f'<rect x="{22+i*33}" y="{95-max(3,round(56*days[d]/max(1,peak)))}" width="21" height="{max(3,round(56*days[d]/max(1,peak)))}" rx="3" fill="{active if days[d] else inactive}"><title>{d}: {days[d]} public events returned</title></rect>' for i,d in enumerate(dates))
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="500" height="124" viewBox="0 0 500 124" role="img" aria-labelledby="t"><title id="t">Public events in the last 14 days, UTC</title><rect width="500" height="124" rx="10" fill="{bg}"/><text x="22" y="23" font-size="12" font-family="system-ui,sans-serif" fill="{ink}">PUBLIC EVENTS / LAST 14 DAYS (UTC)</text>{bars}<text x="22" y="113" font-family="system-ui,sans-serif" font-size="10" fill="{muted}">{dates[0].isoformat()}</text><text x="475" y="113" text-anchor="end" font-family="system-ui,sans-serif" font-size="10" fill="{muted}">{dates[-1].isoformat()}</text></svg>\n'
        (ROOT / "assets").mkdir(exist_ok=True)
        (ROOT / "assets" / f"activity-{'dark' if dark else 'light'}.svg").write_text(svg, encoding="utf-8")
    return line + "\n\n<picture>\n  <source media=\"(prefers-color-scheme: dark)\" srcset=\"./assets/activity-dark.svg\">\n  <img alt=\"Public events in recent 14 days\" src=\"./assets/activity-light.svg\" width=\"500\">\n</picture>\n\n*Updated daily from GitHub's public APIs; recent event results are limited to the public API's available history (up to 300). This is not the GitHub contributions count.*"

def replace(text, name, value):
    start, end = f"<!-- {name}:START -->", f"<!-- {name}:END -->"
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError(f"{name} markers must be unique")
    before, remainder = text.split(start)
    _, after = remainder.split(end)
    return before + start + "\n" + value + "\n" + end + after

def main():
    repos = pages(f"/users/{OWNER}/repos?type=owner")
    if not visible(repos):
        raise ValueError("Unexpected empty list of public projects; refusing to overwrite the catalog")
    events = pages(f"/users/{OWNER}/events/public", max_pages=3)
    path = ROOT / "README.md"
    original = path.read_text(encoding="utf-8")
    updated = replace(original, "SUMMARY", summary(repos))
    updated = replace(updated, "PROJECTS", catalog(repos))
    updated = replace(updated, "ACTIVITY", activity(repos, events, datetime.now(timezone.utc)))
    path.write_text(updated, encoding="utf-8")

if __name__ == "__main__":
    main()
