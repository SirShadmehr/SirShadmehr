"""Generate profile SVG cards from live GitHub data (or --mock for offline preview)."""
import json, os, sys, hashlib, random, datetime as dt, urllib.request
from xml.sax.saxutils import escape as E

USER = os.environ.get("GH_USER", "SirShadmehr")
PINNED = ["movie-recommendation-system", "adult-income-classification", "mall-customer-segmentation", "iris-classification"]
OUT = "assets"
BG, PANEL, LINE = "#050b1a", "#0b1630", "#17305a"
C, P, V, Y, G, T, M = "#22d3ee", "#f472b6", "#a78bfa", "#fbbf24", "#34d399", "#e2e8f0", "#7f93b8"
F = "font-family=\"'Fira Code','JetBrains Mono',Consolas,monospace\""

QUERY = """query($l:String!){user(login:$l){name login bio location createdAt
followers{totalCount} following{totalCount}
repositories(ownerAffiliations:OWNER,isFork:false,first:100,orderBy:{field:STARGAZERS,direction:DESC}){totalCount
nodes{name description stargazerCount primaryLanguage{name}}}
contributionsCollection{totalCommitContributions totalPullRequestContributions
contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""

def fetch():
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"l": USER}}).encode(),
        headers={"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=30))["data"]["user"]

def mock():
    random.seed(7); d0 = dt.date.today() - dt.timedelta(days=363)
    days = [{"date": str(d0 + dt.timedelta(i)), "contributionCount": max(0, int(random.gauss(3, 5)) if random.random() < .6 else 0)} for i in range(364)]
    weeks = [{"contributionDays": days[i:i+7]} for i in range(0, 364, 7)]
    names = [("movie-recommendation-system", "NLP content-based movie recommender", 5, "Python"),
             ("adult-income-classification", "Predict income above 50K with tuned thresholds", 3, "Python"),
             ("mall-customer-segmentation", "K-Means customer groups", 2, "Python"),
             ("iris-classification", "Five models, SVM wins at 93%", 1, "Python")]
    return {"name": "Shadmehr", "login": USER, "bio": "Learn, build, ship, repeat.", "location": "Iran", "createdAt": "2024-01-01T00:00:00Z",
        "followers": {"totalCount": 12}, "following": {"totalCount": 30},
        "repositories": {"totalCount": 14, "nodes": [{"name": n, "description": d, "stargazerCount": s, "primaryLanguage": {"name": l}} for n, d, s, l in names]},
        "contributionsCollection": {"totalCommitContributions": 420, "totalPullRequestContributions": 6, "contributionCalendar": {"totalContributions": sum(x["contributionCount"] for x in days), "weeks": weeks}}}

def k(n): return f"{n/1000:.1f}K".replace(".0K", "K") if n >= 1000 else str(n)
def txt(x, y, s, size=14, fill=T, extra=""): return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" {F} {extra}>{E(str(s))}</text>'
def anim(a, v, d, b=0): return f'<animate attributeName="{a}" values="{v}" dur="{d}s" begin="{b}s" repeatCount="indefinite"/>'

def save(name, w, h, body, label):
    open(f"{OUT}/{name}.svg", "w", encoding="utf-8").write(f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{E(label)}">
<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{BG}"/><stop offset="1" stop-color="#0d1f3d"/></linearGradient>
<linearGradient id="n" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{C}"/><stop offset=".5" stop-color="{V}"/><stop offset="1" stop-color="{P}"/></linearGradient></defs>
<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="18" fill="url(#bg)" stroke="{LINE}" stroke-width="2"/>{body}</svg>''')

def smooth(pts):
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for i in range(len(pts)-1):
        p0, p1, p2, p3 = pts[max(i-1,0)], pts[i], pts[i+1], pts[min(i+2,len(pts)-1)]
        c1 = (p1[0]+(p2[0]-p0[0])/6, p1[1]+(p2[1]-p0[1])/6); c2 = (p2[0]-(p3[0]-p1[0])/6, p2[1]-(p3[1]-p1[1])/6)
        d += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    return d

def streaks(days):
    best = cur = 0
    for x in days:
        cur = cur + 1 if x["contributionCount"] else 0; best = max(best, cur)
    now = 0
    for x in reversed(days):
        if x["contributionCount"]: now += 1
        elif x is days[-1]: continue
        else: break
    return now, best

def avatar_uri():
    import base64
    p = os.path.join(OUT, "avatar.png")
    return "data:image/png;base64," + base64.b64encode(open(p, "rb").read()).decode() if os.path.exists(p) else None

def main():
    AV = avatar_uri()
    u = mock() if "--mock" in sys.argv else fetch()
    os.makedirs(OUT, exist_ok=True)
    repos = u["repositories"]["nodes"]; stars = sum(r["stargazerCount"] for r in repos)
    cc = u["contributionsCollection"]; cal = cc["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    active = sum(1 for d in days if d["contributionCount"]); best = max(days, key=lambda d: d["contributionCount"])
    cur, longest = streaks(days)
    langs = []
    for r in repos:
        l = (r["primaryLanguage"] or {}).get("name")
        if l and l not in langs: langs.append(l)
    langs = langs[:4] or ["Python"]
    name, login = u["name"] or u["login"], u["login"]
    bio = u["bio"] or "Learn → Build → Ship → Repeat"
    since = u["createdAt"][:4]

    # 1 profile card
    if AV:
        b = f'<clipPath id="av"><circle cx="90" cy="95" r="50"/></clipPath><image href="{AV}" x="40" y="45" width="100" height="100" clip-path="url(#av)"/><circle cx="90" cy="95" r="50" fill="none" stroke="url(#n)" stroke-width="4"/>'
    else:
        b = '<circle cx="90" cy="95" r="50" fill="#0b1630" stroke="url(#n)" stroke-width="4"/>' + txt(90, 108, name[0].upper(), 44, C, 'text-anchor="middle" font-weight="800"')
    b += txt(170, 62, "@" + login, 13, M) + txt(170, 105, name, 40, T, 'font-weight="800"') + txt(170, 135, bio[:70], 14, M)
    for i, l in enumerate(langs): b += f'<rect x="{50+i*120}" y="170" width="105" height="28" rx="14" fill="none" stroke="{V}"/>' + txt(102+i*120, 189, l, 12, T, 'text-anchor="middle"')
    b += txt(930, 95, k(stars), 40, G, 'text-anchor="end" font-weight="800"') + txt(930, 120, "TOTAL STARS", 12, M, 'text-anchor="end" letter-spacing="2"')
    save("profile-card", 960, 225, b, f"{name} profile card")

    # 2 signal tiles
    b = txt(30, 44, "Profile Signal", 22, T, 'font-weight="700"') + txt(30, 66, "Live GitHub stats, refreshed daily", 12, M)
    tiles = [("Stars", k(stars), G, min(1, stars/50)), ("Contributions", f'{cal["totalContributions"]:,}', V, min(1, cal["totalContributions"]/2000)),
             ("Repos", u["repositories"]["totalCount"], "#60a5fa", min(1, u["repositories"]["totalCount"]/50)), ("Followers", k(u["followers"]["totalCount"]), C, min(1, u["followers"]["totalCount"]/100))]
    for i, (lab, val, col, frac) in enumerate(tiles):
        x = 30 + i*225
        b += f'<rect x="{x}" y="90" width="205" height="105" rx="14" fill="{PANEL}" stroke="{LINE}"/>' + txt(x+18, 122, lab, 13, T) + txt(x+18, 162, val, 32, col, 'font-weight="800"')
        b += f'<rect x="{x+18}" y="176" width="169" height="6" rx="3" fill="#13244a"/><rect x="{x+18}" y="176" width="{max(8,169*frac):.0f}" height="6" rx="3" fill="{col}"><animate attributeName="width" from="0" to="{max(8,169*frac):.0f}" dur="1.5s" fill="freeze"/></rect>'
    save("signal", 960, 225, b, "Profile signal tiles")

    # 3 activity chart + heatmap
    last = days[-90:]; mx = max(1, max(d["contributionCount"] for d in last))
    pts = [(60 + i*(860/89), 235 - d["contributionCount"]/mx*115) for i, d in enumerate(last)]
    b = txt(30, 36, f"CONTRIBUTION ACTIVITY · @{login.upper()}", 12, M, 'letter-spacing="2"')
    for i, (v, lab, s) in enumerate([(sum(d["contributionCount"] for d in last), "last 90 days", C), (sum(1 for d in last if d["contributionCount"]), "active days", T), (best["contributionCount"], f'best day · {best["date"][5:]}', T), (f"{cur}d", "current streak", T)]):
        b += txt(30+i*230, 70, f"{v:,}" if isinstance(v, int) else v, 28, s, 'font-weight="800"') + txt(30+i*230, 90, lab, 11, M)
    path = smooth(pts)
    b += f'<path d="{path}" fill="none" stroke="{C}" stroke-width="3" stroke-linecap="round" stroke-dasharray="3000" stroke-dashoffset="3000"><animate attributeName="stroke-dashoffset" from="3000" to="0" dur="3s" fill="freeze"/></path>'
    bi = max(range(len(last)), key=lambda i: last[i]["contributionCount"]); px, py = pts[bi]
    b += f'<circle cx="{px:.0f}" cy="{py:.0f}" r="6" fill="{BG}" stroke="{C}" stroke-width="3">{anim("r","5;9;5",2)}</circle>'
    b += txt(30, 254, f'{cal["totalContributions"]:,} contributions in the last year · longest streak {longest} days', 11, M)
    cols = cal["weeks"][-40:]
    for ci, w in enumerate(cols):
        for ri, d in enumerate(w["contributionDays"]):
            n = d["contributionCount"]; op = 0.08 if n == 0 else min(1, 0.3 + n/8)
            b += f'<rect x="{30+ci*22.5:.1f}" y="{270+ri*13}" width="17" height="10" rx="2" fill="{C}" opacity="{op:.2f}"/>'
    save("activity", 960, 365, b, "Contribution activity chart and heatmap")

    # 4 terminal / neofetch
    b = "".join(f'<circle cx="{30+i*22}" cy="28" r="7" fill="{c}"/>' for i, c in enumerate([P, Y, G])) + txt(480, 33, f"{login.lower()}@github ~ $ ./profile-scan --live", 13, M, 'text-anchor="middle"') + txt(930, 33, "● LIVE", 12, C, 'text-anchor="end"')
    b += f'<rect x="30" y="56" width="330" height="300" rx="12" fill="{PANEL}" stroke="{LINE}"/>' + txt(48, 80, "VISUAL_MAP", 12, C)
    random.seed(login)
    ramp = " .:;o0#@"
    for r in range(18):
        row = ""
        for c in range(38):
            dist = (((c-19)/19)**2 + ((r-9)/9)**2) ** .5
            dens = max(0, 1 - dist) * (0.6 + 0.4*random.random())
            row += ramp[min(7, int(dens*8))]
        b += txt(48, 102+r*14.5, row, 10, V, 'opacity=".8" xml:space="preserve"')
    b += f'<rect x="30" y="56" width="330" height="3" fill="{C}" opacity=".6"><animate attributeName="y" values="56;350;56" dur="5s" repeatCount="indefinite"/></rect>'
    b += f'<rect x="380" y="56" width="550" height="300" rx="12" fill="{PANEL}" stroke="{LINE}"/>' + txt(398, 80, "SYSTEM_INFO", 12, C)
    rows = [("Subject", name), ("Handle", "@" + login), ("Role", "Aspiring ML Engineer"), ("Status", "Building | Learning | Shipping"), ("Languages", ", ".join(langs)), ("Repositories", u["repositories"]["totalCount"]), ("Contributions", f'{cal["totalContributions"]:,}'), ("Stars", k(stars)), ("Followers", k(u["followers"]["totalCount"])), ("Active Days", active), ("On GitHub", f"since {since}"), ("Contact", f"github.com/{login}")]
    for i, (a, v) in enumerate(rows): b += txt(398, 108+i*20.5, a, 12, C, 'font-weight="700"') + txt(540, 108+i*20.5, v, 12, T)
    save("terminal", 960, 380, b, "Terminal style profile scan")

    # 5 project cards
    sel = [r for r in repos if r["name"] in PINNED] or repos[:4]
    sel = (sel + [r for r in repos if r not in sel])[:4]
    b = txt(30, 42, "> PROJECTS", 20, G, 'font-weight="700"')
    for i, r in enumerate(sel):
        x, y = 30 + (i % 2)*465, 66 + (i//2)*125
        h = hashlib.md5(r["name"].encode()).digest()
        b += f'<rect x="{x}" y="{y}" width="445" height="108" rx="14" fill="{PANEL}" stroke="{LINE}"/>'
        for gy in range(5):
            for gx in range(3):
                if h[gy*3+gx] % 2:
                    for mx_ in (gx, 4-gx): b += f'<rect x="{x+22+mx_*13}" y="{y+22+gy*13}" width="12" height="12" fill="#3b82f6"/>'
        b += txt(x+110, y+36, r["name"], 16, T, 'font-weight="700"') + txt(x+110, y+58, (r["description"] or "")[:46], 11, M)
        b += txt(x+110, y+92, f'★ {k(r["stargazerCount"])}', 15, G, 'font-weight="700"') + txt(x+425, y+92, (r["primaryLanguage"] or {}).get("name", ""), 12, T, 'text-anchor="end"')
    save("projects", 960, 320, b, "Featured project cards")

    # 6 comic card
    b = f'<rect x="1" y="1" width="958" height="60" rx="18" fill="{Y}"/><rect x="1" y="40" width="958" height="21" fill="{Y}"/>'
    b += txt(30, 20, f"@{login.upper()} PRESENTS", 11, "#111", 'font-weight="800"') + txt(30, 56, name.upper(), 34, "#111", 'font-weight="900" font-style="italic"')
    b += f'<rect x="830" y="10" width="110" height="45" rx="4" fill="#fff" stroke="#111" stroke-width="2"/>' + txt(885, 30, "ISSUE", 10, "#111", 'text-anchor="middle" font-weight="800"') + txt(885, 50, f"#{dt.date.today().year-2000}", 18, P, 'text-anchor="middle" font-weight="900"')
    b += f'<rect x="1" y="61" width="958" height="168" fill="#fff8e1"/><ellipse cx="380" cy="130" rx="185" ry="40" fill="#fff" stroke="#111" stroke-width="3"/>' + txt(380, 125, "Whatever I learn,", 15, "#111", 'text-anchor="middle" font-weight="700"') + txt(380, 147, "I turn into something practical!", 15, "#111", 'text-anchor="middle" font-weight="700"')
    pts_ = " ".join(f"{120+55*(1 if j%2==0 else .62)*__import__('math').cos(j*3.14159/8):.0f},{190+55*(1 if j%2==0 else .62)*__import__('math').sin(j*3.14159/8):.0f}" for j in range(16))
    b += f'<polygon points="{pts_}" fill="{P}" stroke="#111" stroke-width="3">{anim("opacity",".85;1;.85",1.5)}</polygon>' + txt(120, 186, f"★ {k(stars)}", 17, "#fff", 'text-anchor="middle" font-weight="900"') + txt(120, 204, "STARS!", 13, "#fff", 'text-anchor="middle" font-weight="900"')
    for j in range(8): b += f'<rect x="{560+j*47}" y="75" width="30" height="150" fill="{C}" opacity=".18" transform="skewX(-12)"/>'
    if AV: b += f'<rect x="760" y="72" width="156" height="150" fill="{C}" stroke="#111" stroke-width="4"/><image href="{AV}" x="768" y="76" width="140" height="140"/>'
    b += txt(640, 160, "🤖 📸 ♟️", 34, "#111", 'text-anchor="middle"')
    b += f'<rect x="1" y="229" width="958" height="30" rx="0" fill="{Y}"/>' + txt(20, 249, "IN THIS ISSUE: " + " · ".join(r["name"].split("-")[0].upper() for r in sel[:3]), 12, "#111", 'font-weight="800"')
    save("comic", 960, 260, b, "Comic book style profile card")

    # 7 pixel room (static art, animated cat + screen)
    b = f'<rect x="20" y="20" width="920" height="300" rx="10" fill="#1a2240"/><rect x="20" y="270" width="920" height="50" fill="#6b4226"/>'
    b += f'<rect x="60" y="50" width="140" height="110" fill="#0b1226" stroke="#6b4226" stroke-width="6"/><rect x="127" y="50" width="6" height="110" fill="#6b4226"/>' + "".join(f'<rect x="{x}" y="{y}" width="4" height="4" fill="#fff" opacity=".8">{anim("opacity",".2;1;.2",random.randint(2,5))}</rect>' for x, y in [(80, 70), (100, 120), (160, 80), (170, 140), (90, 100)])
    b += f'<rect x="330" y="40" width="300" height="36" fill="#fff8e1" stroke="#111" stroke-width="3"/>' + txt(480, 66, name.upper(), 24, "#111", 'text-anchor="middle" font-weight="900"')
    b += f'<rect x="380" y="95" width="200" height="110" fill="#0b1226" stroke="#7f93b8" stroke-width="4"/>'
    for i, line in enumerate(["> git log --oneline", "feat: add movie recommender", "feat: tune threshold", "fix: stop data leakage", "> python train.py"]): b += txt(390, 115+i*18, line, 9, G)
    b += f'<rect x="364" y="215" width="232" height="10" fill="#8b5a2b"/><rect x="380" y="225" width="8" height="45" fill="#8b5a2b"/><rect x="572" y="225" width="8" height="45" fill="#8b5a2b"/><rect x="600" y="198" width="22" height="20" fill="#e5e7eb"/>'
    b += f'<rect x="255" y="190" width="40" height="8" fill="{Y}"/><rect x="270" y="198" width="6" height="72" fill="#555"/>'
    b += f'<rect x="130" y="240" width="40" height="30" fill="#b45309"/><rect x="146" y="205" width="8" height="35" fill="{G}"/><rect x="132" y="210" width="16" height="8" fill="{G}"/><rect x="152" y="218" width="16" height="8" fill="{G}"/>'
    for i, c in enumerate(["#3b82f6", Y, G, P, "#ef4444"]): b += f'<rect x="{720+i*14}" y="{98-(i%3)*6}" width="12" height="{34+(i%3)*6}" fill="{c}"/>'
    b += '<rect x="710" y="132" width="90" height="6" fill="#8b5a2b"/>'
    b += f'<g><rect x="720" y="245" width="70" height="22" rx="6" fill="#fb923c"/><rect x="780" y="236" width="22" height="22" rx="5" fill="#fb923c"/><rect x="722" y="238" width="30" height="8" fill="#fb923c"/>{anim("opacity","1;.85;1",3)}</g>' + txt(815, 232, "z", 16, T, 'opacity=".8"') + f'<text x="830" y="218" font-size="12" fill="{T}" {F}>z{anim("opacity","0;1;0",3)}</text>'
    b += txt(480, 300, f"Learn → Build → Ship → Repeat", 13, "#fde68a", 'text-anchor="middle"')
    save("room", 960, 340, b, "Pixel art developer room")
    print("generated", len(os.listdir(OUT)), "assets")

main()
