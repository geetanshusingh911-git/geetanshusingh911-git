import json
import os
from collections import Counter
from pathlib import Path
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape

owner = "geetanshusingh911-git"

def fetch(endpoint, query=None):
    body = json.dumps({"query": query}).encode() if query else None
    headers = {"Authorization": "Bearer " + os.environ["GH_TOKEN"],
               "Content-Type": "application/json"}
    with urlopen(Request("https://api.github.com/" + endpoint, body, headers), timeout=30) as result:
        data = json.load(result)
    if isinstance(data, dict) and (data.get("errors") or data.get("incomplete_results")):
        raise ValueError("Incomplete GitHub response for " + endpoint)
    return data

counts = Counter()
total = stars = 0
page = 1
while True:
    repos = fetch(f"users/{owner}/repos?type=owner&per_page=100&page={page}")
    for repo in repos:
        if repo["private"]:
            continue
        stars += repo["stargazers_count"]
        if repo["fork"] or repo["name"].lower() == owner:
            continue
        total += 1
        if repo["language"]:
            counts[repo["language"]] += 1
    if len(repos) < 100:
        break
    page += 1

commits = fetch(f"search/commits?q=author:{owner}+is:public&per_page=1")["total_count"]
def user(fields):
    query = 'query { user(login:"' + owner + '") { ' + fields + ' } }'
    return fetch("graphql", query)["data"]["user"]

years = user("contributionsCollection { contributionYears }")["contributionsCollection"]["contributionYears"]
fields = ' '.join(f'y{y}: contributionsCollection(from:"{y}-01-01T00:00:00Z",to:"{y}-12-31T23:59:59Z") {{ contributionCalendar {{ totalContributions }} }}' for y in years)
contributions = sum(v["contributionCalendar"]["totalContributions"] for v in user(fields).values()) if years else 0

svg = Path(".github/header.txt").read_text()
colors = ["#6bf2d0", "#ff9368", "#b9a3ff", "#6bf2d0"]
metrics = [("COMMITS", commits), ("STARS", stars), ("CONTRIBUTIONS", contributions), ("REPOS", total)]
icons = ["M0 0h8m14 0h8M22 0a7 7 0 1 1-14 0a7 7 0 1 1 14 0", "M15-14l4 9 11 1-8 7 2 11-9-6-9 6 2-11-8-7 11-1Z","M0 0h7l5-12 6 24 5-12h8","M2-12h24v24H2ZM8-12v24M13-6h8"]
for i, (label, value) in enumerate(metrics):
    x = 26 + i * 240
    color = colors[i]
    svg += f'<path transform="translate({x} 45)" d="{icons[i]}" fill="none" stroke="{color}" stroke-width="2.5"/>'
    svg += f'<text x="{x+48}" y="47" font-size="34" font-weight="700" fill="#eff6fa">{value:,}</text>'
    svg += f'<text x="{x+48}" y="71" font-size="17" letter-spacing="1" fill="{color}">{label}</text>'
    if i:
        svg += f'<path d="M{x-26} 22v48" stroke="#345465"/>'
svg += '<path d="M24 90H936" stroke="#345465"/>'
top = sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))[:3]
for i, (name, count) in enumerate(top):
    x = 26 + i * 316
    color = colors[i]
    width = max(1, round(278 * count / top[0][1]))
    size = min(18, 340 // len(name))
    svg += f'<text x="{x}" y="119" font-size="{size}" fill="#eff6fa">{escape(name)}</text>'
    svg += f'<text x="{x+278}" text-anchor="end" y="119" font-size="18" fill="{color}">{count:02}</text>'
    svg += f'<path d="M{x} 136h278" stroke="#223146" stroke-width="6"/><path d="M{x} 136h{width}" stroke="{color}" stroke-width="6" class="bar"/>'
Path("languages.svg").write_text(svg + "</svg>\n", encoding="utf-8")
print(metrics, top)
