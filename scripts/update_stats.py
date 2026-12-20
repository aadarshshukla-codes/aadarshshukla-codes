"""Builds assets/stats.svg and assets/langs.svg from the GitHub API (run by .github/workflows/stats.yml)."""
import json, os, urllib.request
from datetime import datetime, timedelta, timezone
from xml.sax.saxutils import escape

USER = os.environ.get("GH_USER", "aadarshshukla-codes")
TOKEN = os.environ.get("GH_TOKEN", "")
COLORS = {"Python": "#3572A5", "C": "#9aa0a6", "C++": "#f34b7d", "JavaScript": "#f1e05a", "HTML": "#e34c26",
          "CSS": "#8a63d2", "TypeScript": "#3178c6", "Java": "#b07219", "Shell": "#89e051",
          "Kotlin": "#A97BFF", "Dart": "#00B4AB", "Jupyter Notebook": "#DA5B0B"}
FONT = "font-family:'Segoe UI',Ubuntu,Helvetica,Arial,sans-serif"

def api(path, data=None):
    req = urllib.request.Request("https://api.github.com" + path,
        data=json.dumps(data).encode() if data else None,
        headers={"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)

repos, page = [], 1
while True:
    batch = api(f"/users/{USER}/repos?per_page=100&type=owner&page={page}")
    repos += batch
    if len(batch) < 100: break
    page += 1
repos = [r for r in repos if not r["fork"]]
langs = {}
for r in repos:
    for k, v in api(f"/repos/{r['full_name']}/languages").items():
        langs[k] = langs.get(k, 0) + v
total = sum(langs.values()) or 1
top = sorted(langs.items(), key=lambda x: -x[1])[:6]

since = (datetime.now(timezone.utc) - timedelta(days=365)).strftime("%Y-%m-%dT%H:%M:%SZ")
u = api("/graphql", {"query": 'query($u:String!,$s:DateTime!){user(login:$u){name followers{totalCount} repositories(ownerAffiliations:OWNER){totalCount} '
     'contributionsCollection(from:$s){totalCommitContributions totalPullRequestContributions totalIssueContributions}}}',
     "variables": {"u": USER, "s": since}})["data"]["user"]
c = u["contributionsCollection"]
name = u["name"] or USER
rows = [("Total Stars Earned", sum(r["stargazers_count"] for r in repos)),
        ("Commits (last 12 months)", c["totalCommitContributions"]),
        ("Total PRs", c["totalPullRequestContributions"]),
        ("Total Issues", c["totalIssueContributions"]),
        ("Repositories", u["repositories"]["totalCount"])]

def card(w, h, title, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">'
            f'<style>text{{{FONT}}}.ti{{font-size:18px;font-weight:600;fill:#58a6ff}}.lb{{font-size:14px;font-weight:600;fill:#c9d1d9}}.vl{{font-size:14px;font-weight:700;fill:#c9d1d9}}</style>'
            f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="6" fill="#0d1117" stroke="#30363d"/>'
            f'<text class="ti" x="24" y="34">{escape(title)}</text>{body}</svg>')

b = []
for i, (k, v) in enumerate(rows):
    y = 72 + i * 27
    b.append(f'<circle cx="31" cy="{y-5}" r="4" fill="#58a6ff"/><text class="lb" x="46" y="{y}">{escape(k)}:</text>'
             f'<text class="vl" x="300" y="{y}" text-anchor="end">{v}</text>')
open("assets/stats.svg", "w").write(card(330, 210, f"{name}'s GitHub Stats", "".join(b)))

W = 360
b = [f'<rect x="24" y="52" width="{W-48}" height="9" rx="4.5" fill="#21262d"/>']
x = 24.0
for n, v in top:
    w = (W - 48) * v / total
    b.append(f'<rect x="{x:.1f}" y="52" width="{max(w,2):.1f}" height="9" fill="{COLORS.get(n, "#8b949e")}"/>')
    x += w
for i, (n, v) in enumerate(top):
    cx, cy = 24 + (i % 2) * 165, 92 + (i // 2) * 28
    b.append(f'<circle cx="{cx+5}" cy="{cy-5}" r="5" fill="{COLORS.get(n, "#8b949e")}"/>'
             f'<text class="lb" x="{cx+16}" y="{cy}" style="font-weight:400">{escape(n)} {100*v/total:.1f}%</text>')
open("assets/langs.svg", "w").write(card(W, 210, "Most Used Languages", "".join(b)))
