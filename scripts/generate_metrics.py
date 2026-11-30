#!/usr/bin/env python3
"""Generate a GitHub profile metrics dashboard as a self-contained SVG.

Repository, language, commit and PR figures use public GitHub REST data. The
contribution calendar uses GitHub's profile-visible GraphQL contribution
calendar through the workflow token; restricted contributions remain
anonymised by GitHub. No third-party image service or Python package is needed.
"""
from __future__ import annotations

import collections
import datetime as dt
import html
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

API = "https://api.github.com"
USER = os.environ.get("GITHUB_USER", "Rai09Tejas")
TZ = ZoneInfo("Europe/London")
MAX_LANGUAGE_REPOS = 45
EVENT_PAGES = 3
EVENT_PAGE_SIZE = 100

PALETTE = {
    "bg": "#0D1117",
    "panel": "#161B22",
    "panel_alt": "#111923",
    "border": "#30363D",
    "text": "#E6EDF3",
    "muted": "#8B949E",
    "blue": "#58A6FF",
    "cyan": "#39C5BB",
    "lime": "#B7D66D",
    "violet": "#A78BFA",
    "coral": "#F28B82",
    "grid0": "#21262D",
    "grid1": "#0E4429",
    "grid2": "#006D32",
    "grid3": "#26A641",
    "grid4": "#39D353",
}

LANGUAGE_COLORS = {
    "Python": "#3572A5", "Java": "#B07219", "Go": "#00ADD8",
    "C++": "#F34B7D", "C": "#555555", "JavaScript": "#F1E05A",
    "TypeScript": "#3178C6", "Dart": "#00B4AB", "HTML": "#E34C26",
    "CSS": "#563D7C", "Shell": "#89E051", "Kotlin": "#A97BFF",
    "Swift": "#F05138", "C#": "#178600", "PHP": "#4F5D95",
    "Dockerfile": "#384D54", "Ruby": "#701516", "Jupyter Notebook": "#DA5B0B",
    "Objective-C": "#438EFF", "Rust": "#DEA584", "Vue": "#41B883",
    "SCSS": "#C6538C", "Makefile": "#427819", "SQL": "#E38C00",
}

DEV_EVENT_TYPES = {
    "PushEvent", "PullRequestEvent", "IssuesEvent", "IssueCommentEvent",
    "PullRequestReviewEvent", "PullRequestReviewCommentEvent",
    "CommitCommentEvent", "CreateEvent",
}


def request_json(path: str, *, retries: int = 3):
    url = path if path.startswith("https://") else API + path
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "Rai09Tejas-profile-metrics/1.0",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=25) as response:
                body = response.read().decode("utf-8")
                return json.loads(body), response.headers
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:500]
            if exc.code in (403, 429) and attempt < retries - 1:
                reset = exc.headers.get("X-RateLimit-Reset")
                wait = max(2, min(30, int(reset) - int(time.time()))) if reset else 5
                time.sleep(wait)
                continue
            raise RuntimeError(f"GitHub API returned HTTP {exc.code}: {detail}") from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            if attempt == retries - 1:
                raise RuntimeError(f"Could not reach GitHub API: {exc}") from exc
            time.sleep(2 ** attempt)
    raise RuntimeError("GitHub API request failed after retries")


def paged_repositories():
    repos = []
    page = 1
    while page <= 10:
        data, headers = request_json(
            f"/users/{urllib.parse.quote(USER)}/repos?type=owner&sort=updated&per_page=100&page={page}"
        )
        repos.extend(data)
        if len(data) < 100 or 'rel="next"' not in headers.get("Link", ""):
            break
        page += 1
    return [r for r in repos if not r.get("fork", False) and not r.get("archived", False)]


def search_count(query: str) -> int:
    encoded = urllib.parse.urlencode({"q": query, "per_page": "1"})
    data, _ = request_json("/search/issues?" + encoded)
    return int(data.get("total_count", 0))


def count_public_commits() -> int:
    encoded = urllib.parse.urlencode({"q": f"author:{USER}", "per_page": "1"})
    data, _ = request_json("/search/commits?" + encoded)
    return int(data.get("total_count", 0))


def collect_languages(repos):
    totals = collections.Counter()
    # The account currently has fewer than this cap. If that changes, the
    # dashboard explicitly records the repo subset used in the language panel.
    selected = repos[:MAX_LANGUAGE_REPOS]
    for repo in selected:
        full_name = repo.get("full_name")
        if not full_name:
            continue
        data, _ = request_json(f"/repos/{full_name}/languages")
        for name, byte_count in data.items():
            if isinstance(byte_count, int) and byte_count > 0:
                totals[name] += byte_count
    return totals, len(selected)



def collect_contribution_calendar():
    """Read the profile-visible contribution calendar for the current year.

    The workflow token is scoped to this profile repository. GitHub may expose
    anonymised restricted contribution counts according to the account's
    profile settings, but does not expose private repository names or content.
    """
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        return None
    now_utc = dt.datetime.now(dt.timezone.utc)
    from_utc = dt.datetime(now_utc.year, 1, 1, tzinfo=dt.timezone.utc)
    query = """
    query($login: String!, $from: DateTime!, $to: DateTime!) {
      user(login: $login) {
        contributionsCollection(from: $from, to: $to) {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
              }
            }
          }
        }
      }
    }
    """
    payload = {
        "query": query,
        "variables": {
            "login": USER,
            "from": from_utc.isoformat().replace("+00:00", "Z"),
            "to": now_utc.isoformat().replace("+00:00", "Z"),
        },
    }
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "Rai09Tejas-profile-metrics/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as response:
            result = json.loads(response.read().decode("utf-8"))
        if result.get("errors"):
            print("Contribution calendar unavailable; falling back to public events.")
            return None
        user = (result.get("data") or {}).get("user") or {}
        collection = user.get("contributionsCollection") or {}
        calendar = collection.get("contributionCalendar") or {}
        if not calendar:
            return None
        daily = {}
        for week in calendar.get("weeks", []):
            for day in week.get("contributionDays", []):
                day_date = dt.date.fromisoformat(day["date"])
                daily[day_date] = int(day.get("contributionCount", 0))
        total = int(calendar.get("totalContributions", 0))
        return daily, total
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, ValueError, KeyError) as exc:
        print(f"Contribution calendar unavailable ({exc}); falling back to public events.")
        return None

def collect_events():
    today = dt.datetime.now(TZ).date()
    cutoff = today - dt.timedelta(days=89)
    events = []
    for page in range(1, EVENT_PAGES + 1):
        data, _ = request_json(
            f"/users/{urllib.parse.quote(USER)}/events/public?per_page={EVENT_PAGE_SIZE}&page={page}"
        )
        if not data:
            break
        events.extend(data)
        oldest = data[-1].get("created_at")
        if oldest:
            oldest_date = dt.datetime.fromisoformat(oldest.replace("Z", "+00:00")).astimezone(TZ).date()
            if oldest_date < cutoff:
                break
        if len(data) < EVENT_PAGE_SIZE:
            break

    daily = collections.Counter()
    for event in events:
        if event.get("type") not in DEV_EVENT_TYPES:
            continue
        created = event.get("created_at")
        if not created:
            continue
        day = dt.datetime.fromisoformat(created.replace("Z", "+00:00")).astimezone(TZ).date()
        if cutoff <= day <= today:
            daily[day] += 1
    return daily, cutoff, today


def streak_values(daily, today):
    active_days = sorted(day for day, count in daily.items() if count > 0)
    longest = current = run = 0
    previous = None
    for day in active_days:
        if previous is not None and day == previous + dt.timedelta(days=1):
            run += 1
        else:
            run = 1
        longest = max(longest, run)
        previous = day

    active_set = set(active_days)
    anchor = today if today in active_set else today - dt.timedelta(days=1)
    if anchor not in active_set:
        current = 0
    else:
        current = 1
        cursor = anchor - dt.timedelta(days=1)
        while cursor in active_set:
            current += 1
            cursor -= dt.timedelta(days=1)
    return len(active_days), current, longest


def esc(value) -> str:
    return html.escape(str(value), quote=True)


def text(x, y, value, *, size=14, color=None, weight=400, anchor="start", letter=None):
    attrs = [
        f'x="{x}"', f'y="{y}"', f'font-size="{size}"',
        f'fill="{color or PALETTE["text"]}"', f'font-weight="{weight}"',
        f'text-anchor="{anchor}"',
    ]
    if letter is not None:
        attrs.append(f'letter-spacing="{letter}"')
    return f'<text {" ".join(attrs)}>{esc(value)}</text>'


def rect(x, y, width, height, fill, *, rx=12, stroke=None, sw=1):
    extra = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    return f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{rx}" fill="{fill}"{extra}/>'


def render_svg(stars, commits, prs, issues, contributions_ytd, repo_count, languages, language_repo_count,
               daily, cutoff, today, updated_at, activity_source):
    W, H = 1120, 760
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="title desc">',
        '<title id="title">Tejas Rai — GitHub development metrics</title>',
        '<desc id="desc">Public GitHub repository stars, commits, pull requests, issues, language footprint and a recent public activity heatmap with streak indicators.</desc>',
        '<defs>',
        '<linearGradient id="topGlow" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#142A3B"/><stop offset="1" stop-color="#171A2A"/></linearGradient>',
        '<linearGradient id="accent" x1="0" y1="0" x2="1" y2="0"><stop stop-color="#58A6FF"/><stop offset=".55" stop-color="#39C5BB"/><stop offset="1" stop-color="#A78BFA"/></linearGradient>',
        '<filter id="softGlow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>',
        '</defs>',
        rect(0, 0, W, H, PALETTE["bg"], rx=22, stroke=PALETTE["border"], sw=1.5),
        rect(1, 1, W-2, 7, "url(#accent)", rx=3),
        text(36, 52, "DEVELOPMENT METRICS", size=25, weight=750),
        text(1083, 50, "PUBLIC GITHUB DATA", size=11, color=PALETTE["muted"], weight=700, anchor="end", letter="1.5"),
        text(37, 82, "A live snapshot of code, collaboration and activity", size=13, color=PALETTE["muted"]),
    ]

    kpis = [
        ("PUBLIC STARS", stars, PALETTE["blue"], "Across non-forked public repositories"),
        ("PUBLIC COMMITS", f"{commits:,}", PALETTE["cyan"], "Indexed public commit history"),
        ("PULL REQUESTS", f"{prs:,}", PALETTE["violet"], "Public PRs opened"),
        ("ISSUES", f"{issues:,}", PALETTE["coral"], "Public issues opened"),
        ("CONTRIBUTIONS YTD", f"{contributions_ytd:,}" if contributions_ytd is not None else "—",
         PALETTE["lime"], "GitHub profile calendar"),
    ]
    x0, gap, card_w, card_y, card_h = 36, 10, 202, 106, 112
    for i, (label, value, accent, detail) in enumerate(kpis):
        x = x0 + i * (card_w + gap)
        out.append(rect(x, card_y, card_w, card_h, PALETTE["panel"], rx=13, stroke=PALETTE["border"]))
        out.append(rect(x+15, card_y+16, 4, 29, accent, rx=2))
        out.append(text(x+30, card_y+31, label, size=11, color=PALETTE["muted"], weight=700, letter="1.1"))
        out.append(text(x+30, card_y+73, f"{value:,}" if isinstance(value, int) else value, size=30, weight=750))
        out.append(text(x+30, card_y+96, detail, size=10, color=PALETTE["muted"]))

    # Public activity heatmap.
    hx, hy, hw, hh = 36, 242, 610, 280
    out.append(rect(hx, hy, hw, hh, PALETTE["panel"], rx=14, stroke=PALETTE["border"]))
    out.append(text(hx+22, hy+34, "PUBLIC DEVELOPMENT ACTIVITY", size=15, weight=700))
    activity_subtitle = ("GitHub profile contribution calendar · last 90 days"
                         if activity_source == "calendar"
                         else "Visible public development events · last 90 days")
    out.append(text(hx+22, hy+57, activity_subtitle, size=10, color=PALETTE["muted"]))
    weekday_labels = [("Mon", 0), ("Wed", 2), ("Fri", 4)]
    gx, gy, cell, step = hx+78, hy+92, 11, 15
    for label, row in weekday_labels:
        out.append(text(hx+22, gy+row*step+9, label, size=9, color=PALETTE["muted"]))
    week_start = today - dt.timedelta(days=today.weekday()) - dt.timedelta(weeks=12)
    max_count = max(daily.values(), default=1)
    colors = [PALETTE["grid0"], PALETTE["grid1"], PALETTE["grid2"], PALETTE["grid3"], PALETTE["grid4"]]
    for col in range(13):
        for row in range(7):
            day = week_start + dt.timedelta(days=col*7+row)
            count = daily.get(day, 0)
            if count == 0:
                level = 0
            else:
                ratio = count / max_count
                level = 1 if ratio <= .25 else 2 if ratio <= .5 else 3 if ratio <= .75 else 4
            x, y = gx + col*step, gy + row*step
            out.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="{colors[level]}"><title>{esc(day.isoformat())}: {count} public development events</title></rect>')
    months = []
    for col in range(13):
        day = week_start + dt.timedelta(days=col*7)
        label = day.strftime("%b")
        if not months or months[-1][1] != label:
            months.append((col, label))
    for col, label in months:
        out.append(text(gx+col*step, gy-9, label, size=9, color=PALETTE["muted"]))
    out.append(text(hx+22, hy+236, f"{sum(daily.values()):,} public development events observed", size=11, color=PALETTE["text"], weight=600))
    activity_note = ("Profile-visible contribution counts; restricted contributions may be anonymised by GitHub."
                     if activity_source == "calendar"
                     else "Based on public events only; private activity is not included.")
    out.append(text(hx+22, hy+257, activity_note, size=9, color=PALETTE["muted"]))

    # Languages panel.
    lx, ly, lw, lh = 664, 242, 420, 280
    out.append(rect(lx, ly, lw, lh, PALETTE["panel"], rx=14, stroke=PALETTE["border"]))
    out.append(text(lx+22, ly+34, "LANGUAGE FOOTPRINT", size=15, weight=700))
    out.append(text(lx+22, ly+57, f"Code bytes across {language_repo_count} public repositories", size=10, color=PALETTE["muted"]))
    total_bytes = sum(languages.values())
    top_langs = languages.most_common(6)
    bar_x, bar_y, bar_w, bar_h = lx+22, ly+80, lw-44, 13
    current_x = bar_x
    if total_bytes > 0:
        for lang, byte_count in top_langs:
            width = bar_w * byte_count / total_bytes
            color = LANGUAGE_COLORS.get(lang, "#7D8590")
            out.append(f'<rect x="{current_x:.1f}" y="{bar_y}" width="{max(0,width):.1f}" height="{bar_h}" fill="{color}"><title>{esc(lang)}: {byte_count:,} bytes</title></rect>')
            current_x += width
    out.append(f'<rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="6" fill="none" stroke="{PALETTE["border"]}" stroke-width="1"/>')
    legend_y = ly+127
    for idx, (lang, count) in enumerate(top_langs):
        col = idx % 2
        row = idx // 2
        x = lx+22+col*190
        y = legend_y+row*38
        color = LANGUAGE_COLORS.get(lang, "#7D8590")
        pct = (count / total_bytes * 100) if total_bytes else 0
        out.append(f'<circle cx="{x+5}" cy="{y-4}" r="4.5" fill="{color}"/>')
        out.append(text(x+17, y, lang, size=11, color=PALETTE["text"], weight=600))
        out.append(text(x+165, y, f"{pct:.1f}%", size=11, color=PALETTE["muted"], weight=650, anchor="end"))
    if not top_langs:
        out.append(text(lx+22, legend_y, "No public language data available", size=11, color=PALETTE["muted"]))
    out.append(text(lx+22, ly+257, "Share is calculated by source-code bytes, not skill level.", size=9, color=PALETTE["muted"]))

    active_days, current_streak, longest_streak = streak_values(daily, today)
    bottom_y, bottom_h = 544, 110
    summary = [
        ("ACTIVE DAYS", active_days, "with visible public development events", PALETTE["blue"]),
        ("CURRENT STREAK", current_streak, "consecutive active days", PALETTE["cyan"]),
        ("LONGEST STREAK", longest_streak, "within the observed 90-day window", PALETTE["violet"]),
    ]
    summary_w, summary_gap = 338, 15
    for i, (label, value, detail, accent) in enumerate(summary):
        x = 36 + i*(summary_w+summary_gap)
        out.append(rect(x, bottom_y, summary_w, bottom_h, "url(#topGlow)", rx=14, stroke=PALETTE["border"]))
        out.append(text(x+20, bottom_y+30, label, size=10, color=PALETTE["muted"], weight=700, letter="1.2"))
        out.append(text(x+20, bottom_y+75, value, size=32, color=accent, weight=750))
        out.append(text(x+92, bottom_y+72, detail, size=10, color=PALETTE["muted"]))

    updated = updated_at.strftime("%d %b %Y · %H:%M %Z")
    out.append(f'<rect x="36" y="681" width="1048" height="1" fill="{PALETTE["border"]}"/>')
    out.append(text(36, 710, f"Updated {updated}", size=10, color=PALETTE["muted"]))
    out.append(text(1084, 710, f"{repo_count} non-forked public repositories · GitHub profile visibility respected", size=10, color=PALETTE["muted"], anchor="end"))
    out.append('</svg>')
    return "\n".join(out)


def main():
    print(f"Collecting public GitHub data for {USER}…")
    repos = paged_repositories()
    stars = sum(int(repo.get("stargazers_count", 0)) for repo in repos)
    commits = count_public_commits()
    prs = search_count(f"author:{USER} type:pr")
    issues = search_count(f"author:{USER} type:issue")
    languages, language_repo_count = collect_languages(repos)
    now = dt.datetime.now(TZ)
    contribution_data = collect_contribution_calendar()
    if contribution_data:
        daily_all, contributions_ytd = contribution_data
        today = now.date()
        cutoff = today - dt.timedelta(days=89)
        daily = {day: count for day, count in daily_all.items() if cutoff <= day <= today}
        activity_source = "calendar"
    else:
        daily, cutoff, today = collect_events()
        contributions_ytd = None
        activity_source = "events"

    svg = render_svg(stars, commits, prs, issues, contributions_ytd, len(repos), languages,
                     language_repo_count, daily, cutoff, today, now, activity_source)
    os.makedirs("profile", exist_ok=True)
    output_path = os.path.join("profile", "development-metrics.svg")
    with open(output_path, "w", encoding="utf-8") as handle:
        handle.write(svg)
    print(
        f"Wrote {output_path}: {len(repos)} public repos, {stars} stars, "
        f"{commits} public commits, {prs} PRs, {issues} issues, "
        f"contributions_ytd={contributions_ytd}, {len(languages)} languages, "
        f"{sum(daily.values())} recent activity points from {activity_source}."
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Metrics generation failed: {exc}", file=sys.stderr)
        sys.exit(1)
