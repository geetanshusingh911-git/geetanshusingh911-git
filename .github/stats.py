import json
from collections import Counter
from pathlib import Path
from urllib.request import urlopen
from xml.sax.saxutils import escape

owner = "geetanshusingh911-git"
counts = Counter()
total = 0
page = 1
while True:
    with urlopen(f"https://api.github.com/users/{owner}/repos?type=owner&per_page=100&page={page}", timeout=30) as response:
        repos = json.load(response)
    for repo in repos:
        if repo["fork"] or repo["name"].lower() == owner:
            continue
        total += 1
        if repo["language"]:
            counts[repo["language"]] += 1
    if len(repos) < 100:
        break
    page += 1

top = sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))[:3]
svg = Path(".github/header.txt").read_text()
svg += f'<text x="24" y="35" font-size="20" fill="#eff6fa" font-weight="700">{total:02} PUBLIC REPOS</text>'
svg += '<text x="24" y="61" font-size="15" fill="#acbfd0">Top languages</text><text x="24" y="83" font-size="14" fill="#acbfd0">No forks or profile</text>'
for i, (name, count) in enumerate(top):
    x = 230 + i * 240
    color = ["#6bf2d0", "#ff9368", "#b9a3ff"][i]
    width = max(1, round(198 * count / top[0][1]))
    size = min(19, 245 // len(name))
    svg += f'<text x="{x}" y="42" font-size="{size}" fill="#eff6fa" font-weight="700">{escape(name)}</text>'
    svg += f'<text x="{x+198}" text-anchor="end" y="42" font-size="19" fill="{color}">{count:02}</text>'
    svg += f'<path d="M{x} 68h{width}" stroke="{color}" stroke-width="9" class="bar"/>'
Path("languages.svg").write_text(svg + "</svg>\n", encoding="utf-8")
print(total, top)
