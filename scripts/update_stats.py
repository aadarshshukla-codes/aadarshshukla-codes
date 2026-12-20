"""Builds assets/stats.svg from the GitHub API. Run by .github/workflows/stats.yml."""
import json, os, urllib.request
from datetime import datetime, timedelta, timezone

USER = os.environ.get("GH_USER", "aadarshshukla-codes")
TOKEN = os.environ.get("GH_TOKEN", "")
COLORS = {"Python": "#3572A5", "C": "#555555", "C++": "#f34b7d", "JavaScript": "#f1e05a",
          "HTML": "#e34c26", "CSS": "#563d7c", "TypeScript": "#3178c6", "Java": "#b07219",
          "Shell": "#89e051", "Jupyter Notebook": "#DA5B0B", "Dart": "#00B4AB"}

def api(path, data=None):
    req = urllib.request.Request("https://api.github.com" + path,
        data=json.dumps(data).encode() if data else None,
        headers={"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)

repos = []
page = 1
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
top = sorted(langs.items(), key=lambda x: -x[1])[:5]

since = (datetime.now(timezone.utc) - timedelta(days=365)).strftime("%Y-%m-%dT%H:%M:%SZ")
q = {"query": 'query($u:String!,$s:DateTime!){user(login:$u){followers{totalCount} repositories(ownerAffiliations:OWNER){totalCount} '
     'contributionsCollection(from:$s){totalCommitContributions totalPullRequestContributions totalIssueContributions}}}',
     "variables": {"u": USER, "s": since}}
u = api("/graphql", q)["data"]["user"]
c = u["contributionsCollection"]
stars = sum(r["stargazers_count"] for r in repos)

rows = [("Repositories", u["repositories"]["totalCount"]), ("Stars earned", stars),
        ("Commits (last 12 months)", c["totalCommitContributions"]),
        ("Pull requests", c["totalPullRequestContributions"]),
        ("Issues opened", c["totalIssueContributions"]), ("Followers", u["followers"]["totalCount"])]

svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="830" height="230" viewBox="0 0 830 230" role="img" aria-label="GitHub activity and languages">',
 '<style>.bg{fill:#fff;stroke:#d0d7de}.t{fill:#1f2328}.m{fill:#656d76}.h{font:600 16px -apple-system,Segoe UI,Helvetica,Arial,sans-serif}.s{font:14px -apple-system,Segoe UI,Helvetica,Arial,sans-serif}.n{font:600 14px -apple-system,Segoe UI,Helvetica,Arial,sans-serif}.tr{fill:#eaeef2}'
 '@media(prefers-color-scheme:dark){.bg{fill:#0d1117;stroke:#30363d}.t{fill:#e6edf3}.m{fill:#8b949e}.tr{fill:#21262d}}</style>',
 '<rect class="bg" x=".5" y=".5" width="829" height="229" rx="8"/>',
 '<text class="t h" x="24" y="36">Activity</text>']
for i, (k, v) in enumerate(rows):
    y = 68 + i * 26
    svg.append(f'<text class="m s" x="24" y="{y}">{k}</text><text class="t n" x="250" y="{y}" text-anchor="end">{v}</text>')
svg.append('<line x1="415" y1="20" x2="415" y2="210" stroke="#d0d7de" stroke-opacity=".5"/>')
svg.append('<text class="t h" x="440" y="36">Languages</text>')
svg.append('<rect class="tr" x="440" y="52" width="366" height="8" rx="4"/>')
x = 440.0
for name, b in top:
    w = 366 * b / total
    svg.append(f'<rect x="{x:.1f}" y="52" width="{max(w,2):.1f}" height="8" fill="{COLORS.get(name, "#8b949e")}"/>')
    x += w
for i, (name, b) in enumerate(top):
    y = 90 + i * 26
    svg.append(f'<circle cx="446" cy="{y-5}" r="5" fill="{COLORS.get(name, "#8b949e")}"/>'
               f'<text class="t s" x="460" y="{y}">{name}</text>'
               f'<text class="m s" x="806" y="{y}" text-anchor="end">{100*b/total:.1f}%</text>')
svg.append('</svg>')
os.makedirs("assets", exist_ok=True)
open("assets/stats.svg", "w").write("\n".join(svg))
