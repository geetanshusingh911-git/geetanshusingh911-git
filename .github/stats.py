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

colors = ["#57ffe1","#a8ccff","#b19aff","#75e6ff"]
metrics = [("COMMITS", commits), ("STARS", stars), ("CONTRIBUTIONS", contributions), ("REPOS", total)]
for i, (label,value) in enumerate(metrics):
    x = 120+i*240
    svg += f'<text x="{x}" y="46" font-size="36" text-anchor="middle" fill="#f0fcff">{value:,}</text>'
    svg += f'<text x="{x}" y="71" font-size="16" letter-spacing="1" text-anchor="middle" fill="{colors[i]}">{label}</text>'
    if i:
        svg += f'<path d="M{x-120} 24v42" stroke="#23334a"/>'
weeks = user("contributionsCollection { contributionCalendar { weeks { contributionDays { contributionCount } } } }")["contributionsCollection"]["contributionCalendar"]["weeks"][-52:]
values = [sum(day["contributionCount"] for day in week["contributionDays"]) for week in weeks]
svg += '<text x="28" y="111" font-size="15" fill="#adc3d5">WEEKLY ACTIVITY</text><text x="28" y="135" font-size="14" fill="#57ffe1">52 WEEKS</text>'
svg += """<style>@media(prefers-reduced-motion:no-preference){.tower{animation:rise 1s ease-out backwards;transform-box:fill-box;transform-origin:bottom}}@keyframes rise{from{transform:scaleY(.05)}}</style>
<defs><linearGradient id="glass" x2="0" y2="1"><stop stop-color="#ffffff" stop-opacity=".2"/><stop offset="1" stop-color="#040d22" stop-opacity=".66"/></linearGradient>
<pattern id="floor" width="15" height="5" patternUnits="userSpaceOnUse"><path d="M0 0h15" stroke="#060a12" stroke-width="1.6"/></pattern></defs>"""
for i, count in enumerate(values):
    x = 183+i*14.5
    h = max(2, round(45*count/max(1,max(values))))
    c = colors[i//13]
    svg += f'<g transform="translate({x} 140)"><title>Week {i+1} of 52: {count} contributions</title>'
    svg += '<path d="M0 0h10l4-3H4Z" fill="#34465f"/>'
    if count:
        svg += f'<g class="tower" style="animation-delay:{i*.012:.3f}s"><path d="M0 0v-{h}h10v{h}Z" fill="{c}"/><rect width="10" height="{h}" y="-{h}" fill="url(#glass)"/><rect width="10" height="{h}" y="-{h}" fill="url(#floor)"/>'
        svg += f'<path d="M10 0l4-3v-{h}l-4 3Z" fill="{c}" opacity=".5"/><path d="M0 -{h}h10l4-3H4Z" fill="{c}" stroke="#fff" stroke-width=".45"/></g>'
    svg += '</g>'
top = sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))[:3]
languages = "   /   ".join(f"{escape(name)} ({num})" for name,num in top)
svg += f'<text x="480" y="165" text-anchor="middle" fill="#b9c9da" font-size="16">{languages}</text>'
Path("towers.svg").write_text(svg + "</svg>", encoding="utf8")
print(metrics,top)
