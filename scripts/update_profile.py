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
FEATURED = (
    ("meteo", "METEO", "meteo", "Compare weather forecast models.", "https://artuursg.github.io/METEO/"),
    ("fantasy-nba", "Fantasy NBA", "fantasy-nba", "Basketball statistics and analytics.", "https://artuursg.github.io/fantasy-nba/"),
    ("fuel-price", "Fuel Price", "fuel-price", "Track and compare fuel prices.", None),
    ("temp-mail", "Temp Mail", "temp-mail", "Disposable email client.", "https://artuursg.github.io/temp-mail/"),
)
EARLIER = (
    ("codeac", "CodeAC", "Programming practice and frontend experiments"),
    ("homeworks_coding_c", "HomeWorks_Coding_C", "C / C++ and object-oriented programming"),
    ("homeworks_web", "HomeWorks_WEB", "School web development projects"),
    ("python", "Python", "Scripts, automation and data experiments"),
    ("running-coach", "Running Coach", "Open-source project and learning"),
)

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

def card_catalog(repos):
    from html import escape
    known = {r["name"].lower(): r for r in visible(repos)}
    cards = []
    live = []
    for key, name, slug, desc, demo in FEATURED:
        if key not in known:
            continue
        r = known[key]
        url = f"https://github.com/{OWNER}/{r['name']}"
        alt = escape(f"{name}: {desc}", quote=True)
        cards.append(f'<a href="{url}"><picture><source media="(prefers-color-scheme: dark)" '
                     f'srcset="./assets/profile/{slug}-dark.svg"><img src="./assets/profile/{slug}-light.svg" '
                     f'alt="{alt}" width="48%"></picture></a>')
        if demo:
            live.append(f"[{name}]({demo})")
    if not cards:
        return "No featured public projects."
    body = "\n\n".join("\n".join(cards[i:i+2]) for i in range(0, len(cards), 2))
    if live:
        body += "\n\nLive demos: " + ", ".join(live)
    return body

def earlier_catalog(repos):
    known = {r["name"].lower(): r for r in visible(repos)}
    lines = []
    for key, name, description in EARLIER:
        if key in known:
            url = f"https://github.com/{OWNER}/{known[key]['name']}"
            lines.append(f"- [{md(name)}]({url}): {md(description)}")
    return "\n".join(lines) or "No public earlier projects."

def additional_catalog(repos):
    curated = {t[0] for t in FEATURED} | {t[0] for t in EARLIER}
    public = visible(repos)
    lines = []
    for r in sorted(public, key=lambda x: x["name"].lower()):
        if r["name"].lower() in curated:
            continue
        url = f"https://github.com/{OWNER}/{r['name']}"
        lines.append(f"- [{md(r['name'])}]({url})")
    lines.append(f"[All public repositories](https://github.com/{OWNER}?tab=repositories)")
    if any(r["name"].lower() == "meteo" for r in public):
        url = f"https://github.com/{OWNER}/METEO/actions/workflows/ci.yml"
        lines += ["", f"[![METEO CI]({url}/badge.svg?branch=main)]({url})"]
    return "\n".join(lines)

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
    line = f"**{len(repos)}** public projects, **{languages}** primary languages, **{stars}** stars across public projects"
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
    updated = replace(original, "PROJECTS", card_catalog(repos))
    updated = replace(updated, "EARLIER", earlier_catalog(repos))
    updated = replace(updated, "ADDITIONAL", additional_catalog(repos))
    updated = replace(updated, "ACTIVITY", activity(repos, events, datetime.now(timezone.utc)))
    path.write_text(updated, encoding="utf-8")

if __name__ == "__main__":
    main()
