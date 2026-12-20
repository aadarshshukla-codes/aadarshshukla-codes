"""Builds assets/activity.svg (last 30 days of contributions) from the GitHub API."""
import json, os, urllib.request
from datetime import datetime, timedelta, timezone
from xml.sax.saxutils import escape

USER = os.environ.get("GH_USER", "aadarshshukla-codes")
TOKEN = os.environ.get("GH_TOKEN", "")
end = datetime.now(timezone.utc)
start = end - timedelta(days=29)
q = {"query": 'query($u:String!,$f:DateTime!,$t:DateTime!){user(login:$u){name contributionsCollection(from:$f,to:$t){contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}',
     "variables": {"u": USER, "f": start.strftime("%Y-%m-%dT00:00:00Z"), "t": end.strftime("%Y-%m-%dT%H:%M:%SZ")}}
req = urllib.request.Request("https://api.github.com/graphql", data=json.dumps(q).encode(),
    headers={"Authorization": f"Bearer {TOKEN}"})
d = json.load(urllib.request.urlopen(req))["data"]["user"]
days = {x["date"]: x["contributionCount"] for w in d["contributionsCollection"]["contributionCalendar"]["weeks"] for x in w["contributionDays"]}
series = [(start + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(30)]
vals = [days.get(s, 0) for s in series]
name = d["name"] or USER

W, H, L, R, T, B = 830, 290, 56, 24, 64, 44
ymax = max(4, max(vals) + (max(vals) % 2))
px = lambda i: L + (W - L - R) * i / 29
py = lambda v: T + (H - T - B) * (1 - v / ymax)
pts = [(px(i), py(v)) for i, v in enumerate(vals)]
path = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
for i in range(1, len(pts)):
    cx = (pts[i-1][0] + pts[i][0]) / 2
    path += f" C{cx:.1f},{pts[i-1][1]:.1f} {cx:.1f},{pts[i][1]:.1f} {pts[i][0]:.1f},{pts[i][1]:.1f}"
base = H - B
area = f"{path} L{pts[-1][0]:.1f},{base} L{pts[0][0]:.1f},{base} Z"
g = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img">',
     "<style>text{font-family:'Segoe UI',Ubuntu,Helvetica,Arial,sans-serif;fill:#8b949e;font-size:12px}.t{font-size:18px;font-weight:600;fill:#58a6ff}</style>",
     '<defs><linearGradient id="a" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#58a6ff" stop-opacity=".35"/><stop offset="1" stop-color="#58a6ff" stop-opacity="0"/></linearGradient></defs>',
     f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="6" fill="#0d1117" stroke="#30363d"/>',
     f'<text class="t" x="{W/2}" y="34" text-anchor="middle">{escape(name)}\'s Contribution Graph</text>',
     f'<text x="{W/2}" y="52" text-anchor="middle">Last 30 days</text>']
for k in range(0, ymax + 1, max(1, ymax // 4)):
    y = py(k)
    g.append(f'<line x1="{L}" y1="{y:.1f}" x2="{W-R}" y2="{y:.1f}" stroke="#21262d"/><text x="{L-10}" y="{y+4:.1f}" text-anchor="end">{k}</text>')
for i in range(0, 30, 5):
    g.append(f'<text x="{px(i):.1f}" y="{H-18}" text-anchor="middle">{series[i][5:]}</text>')
g.append(f'<path d="{area}" fill="url(#a)"/><path d="{path}" fill="none" stroke="#58a6ff" stroke-width="2.5" stroke-linecap="round"/>')
g += [f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="#0d1117" stroke="#58a6ff" stroke-width="2"/>' for (x, y), v in zip(pts, vals) if v]
g.append('</svg>')
os.makedirs("assets", exist_ok=True)
open("assets/activity.svg", "w").write("\n".join(g))
