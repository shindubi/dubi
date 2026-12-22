#!/usr/bin/env python3
"""1위 선물 — GenRank.com API로 만드는 '선물 1위' 정적 사이트 생성기.

- data/gift_questions_results.json : GenRank.com API v2 `/questions/results` 응답 스냅샷
- gift_config.json                 : 관계(받는 사람) → 질문 큐레이션
- docs/                            : 출력 (GitHub Pages 루트)

새 주(일요일 00:00 KST) 측정이 나오면:
    GENRANK_API_KEY=... python3 build.py --fetch
로 스냅샷을 다시 읽어 사이트를 갱신한다.
"""
import json
import html
import os
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "docs"
CFG = json.loads((ROOT / "gift_config.json").read_text(encoding="utf-8"))
SNAP = ROOT / "data" / "gift_questions_results.json"

# GitHub Pages 절대 주소 (canonical / og:url 용). 다른 곳에 올리면 바꾼다.
BASE_URL = os.environ.get("SITE_BASE_URL", "https://shindubi.github.io/dubi/genrank-gift").rstrip("/")
API_BASE = "https://www.genrank.com/api/v2"
SITE_NAME = "1위 선물"
AUTHOR = "두비ALL"


def esc(s):
    return html.escape(str(s), quote=True)


def all_slugs():
    seen = []
    for r in CFG["recipients"]:
        for s in r["questions"]:
            if s not in seen:
                seen.append(s)
    return seen


def fetch_snapshot():
    key = os.environ.get("GENRANK_API_KEY")
    if not key:
        raise SystemExit("GENRANK_API_KEY 환경변수가 없어 새로 읽을 수 없습니다.")
    slugs = ",".join(all_slugs())
    url = f"{API_BASE}/questions/results?slugs={urllib.parse.quote(slugs, safe=',')}&language=ko"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {key}"})
    with urllib.request.urlopen(req, timeout=60) as r:
        body = r.read()
        quota = r.headers.get("X-Quota-Remaining")
    data = json.loads(body)
    SNAP.parent.mkdir(parents=True, exist_ok=True)
    SNAP.write_bytes(body)
    meta = {"fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "quota_remaining": quota}
    (ROOT / "data" / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"fetched {len(data.get('results', []))} questions (quota remaining: {quota})")
    return data


def aggregate(item):
    """4주 셀(cells_4w)에서 '지금 패널 6곳'의 언급을 합산해 순위를 만든다."""
    ent = {e["id"]: e for e in item["entities"]}
    panel = [m["model_id"] for m in item["models"]]
    pset = set(panel)
    acc = {}
    for c in item["cells_4w"]["cells"]:
        if c["model_id"] not in pset:
            continue  # 예전/별도 표면(bing-copilot 등)은 제외
        m = c.get("mentions") or 0
        if not m:
            continue
        a = acc.setdefault(c["entity_id"], {"mentions": 0, "models": set(), "rank_w": 0.0})
        a["mentions"] += m
        a["models"].add(c["model_id"])
        if c.get("mean_rank"):
            a["rank_w"] += c["mean_rank"] * m
    picks = []
    for eid, a in acc.items():
        e = ent.get(eid)
        if not e:
            continue
        picks.append({
            "id": eid,
            "name": e["name"],
            "slug": e["slug"],
            "mentions": a["mentions"],
            "models": len(a["models"]),
            "avg_rank": round(a["rank_w"] / a["mentions"], 1),
        })
    picks.sort(key=lambda p: (-p["mentions"], p["avg_rank"], p["name"]))
    for i, p in enumerate(picks):
        p["rank"] = i + 1
    return picks


def clean_excerpt(text, n=170):
    """AI 답변 원문에서 마크다운 장식만 걷어내고 첫 n자를 보여 준다."""
    if not text:
        return ""
    t = text.replace("\r", "").replace("\n", " ")
    for tok in ("**", "###", "##", "#", "`"):
        t = t.replace(tok, "")
    t = " ".join(t.split())
    return t if len(t) <= n else t[: n - 1].rstrip() + "…"


def build_data():
    snap = json.loads(SNAP.read_text(encoding="utf-8"))
    items = {r["question"]["slug"]: r for r in snap["results"]}
    out = []
    for slug in all_slugs():
        it = items.get(slug)
        if not it:
            continue
        picks = aggregate(it)
        model_names = {m["model_id"]: m["name"] for m in it["models"]}
        responses = []
        for r in it["responses"]:
            responses.append({
                "model": model_names.get(r["model_id"], r["model_id"]),
                "status": r.get("status"),
                "excerpt": clean_excerpt(r.get("response_text")),
                "cited": sorted({c["domain"] for c in (r.get("citations") or [])})[:6],
            })
        out.append({
            "slug": slug,
            "text": it["question"]["text"],
            "week_start": it.get("week_start"),
            "methodology_version": it.get("methodology_version"),
            "from_week": it["cells_4w"].get("from_week"),
            "to_week": it["cells_4w"].get("to_week"),
            "models": [{"id": m["model_id"], "name": m["name"]} for m in it["models"]],
            "picks": picks,
            "responses": responses,
            "genrank_url": f"https://www.genrank.com/ko-kr/q/{slug}",
        })
    return out


# ---------------------------------------------------------------- html helpers

HEAD = """<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{canon}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="1위 선물">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{og}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{prefix}assets/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@500;700;900&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{prefix}assets/style.css">
</head>
<body>
"""

NAV = """<header class="site-head">
  <a class="brand" href="{prefix}index.html">1위 선물</a>
  <nav>
    <a href="{prefix}index.html#people">관계별</a>
    <a href="{prefix}all.html">질문 전체</a>
    <a href="{prefix}about.html">방법</a>
  </nav>
</header>
<main>
"""

FOOT = """</main>
<footer class="site-foot">
  <p class="src">데이터 출처: <a href="https://www.genrank.com/ko-kr/contest" rel="noopener">GenRank.com</a> — AI 6곳(ChatGPT·네이버 AI 브리핑·네이버 AI탭·Claude·Gemini·구글 AI 개요)에 같은 질문을 묻고 답에 나온 브랜드를 세어 공개하는 순위입니다. AI가 추천한 순위는 품질이나 판매 순위가 아닙니다.</p>
  <p class="fine">질문 큐레이션·화면: {author} · 스냅샷 {when} · <a href="{prefix}about.html">만든 방법</a> · <a href="https://github.com/shindubi/dubi/tree/main/genrank-gift" rel="noopener">GitHub</a></p>
</footer>
<script src="{prefix}assets/app.js"></script>
</body>
</html>
"""


def page(prefix, title, desc, body, canonical_path, og="og/home.png", with_nav=True):
    canon = BASE_URL + "/" + canonical_path.lstrip("/")
    og_url = BASE_URL + "/" + og.lstrip("/")
    h = HEAD.format(title=esc(title), desc=esc(desc), canon=esc(canon), og=esc(og_url), prefix=prefix)
    if with_nav:
        h += NAV.format(prefix=prefix)
    h += body
    h += FOOT.format(prefix=prefix, author=AUTHOR, when=esc(WHEN))
    return h


def stat_line(p):
    return f"6곳 중 {p['models']}곳이 언급 · 4주 24번 중 {p['mentions']}번 · 평균 {p['avg_rank']}위"


WHEN = ""


def short_name(name, n=28):
    return name if len(name) <= n else name[: n - 1] + "…"


# ---------------------------------------------------------------- pages

def write_index(qs):
    recs = CFG["recipients"]
    # 이번 주 발견 — 데이터에서 바로 뽑은 사실
    un = [q for q in qs if q["picks"][0]["models"] == 6]
    tight = sorted(qs, key=lambda q: q["picks"][0]["mentions"] - (q["picks"][1]["mentions"] if len(q["picks"]) > 1 else 0))[:1]
    strong = sorted(qs, key=lambda q: -(q["picks"][0]["mentions"] - (q["picks"][1]["mentions"] if len(q["picks"]) > 1 else 0)))[:1]
    brand_count = len({p["name"] for q in qs for p in q["picks"]})
    week = qs[0]["week_start"] if qs else ""

    cards = []
    for r in recs:
        cards.append(f'''<a class="person" href="gift/{r['id']}.html">
  <span class="person-name">{esc(r['name'])}</span>
  <span class="person-tag">{esc(r['tagline'])}</span>
  <span class="person-arrow" aria-hidden="true">→</span>
</a>''')

    t = tight[0]
    s = strong[0]
    facts = f'''
<section class="facts">
  <h2>이번 주, 데이터가 말한 것</h2>
  <ol>
    <li><b>{len(un)}개 질문</b>은 1위를 <em>여섯 AI 모두</em>가 함께 불렀습니다. {esc(' · '.join(short_name(q["picks"][0]["name"], 18) for q in un[:4]))}{' 등' if len(un) > 4 else ''}.</li>
    <li>가장 팽팽했던 질문은 「{esc(t["text"])}」 — {esc(t["picks"][0]["name"])}({t["picks"][0]["mentions"]}번)과 {esc(t["picks"][1]["name"])}({t["picks"][1]["mentions"]}번)이 한 치 차이였습니다.</li>
    <li>가장 압도적이었던 1위는 「{esc(s["text"])}」의 <b>{esc(short_name(s["picks"][0]["name"], 22))}</b> — 2위의 {round(s["picks"][0]["mentions"] / max(1, s["picks"][1]["mentions"]), 1)}배 언급됐습니다.</li>
    <li>36개 질문에서 이름이 오른 브랜드는 모두 <b>{brand_count:,}개</b>. 질문마다 1위가 하나씩, 모두 {len(qs)}개였습니다.</li>
  </ol>
</section>'''

    body = f'''
<section class="hero">
  <p class="kicker">GenRank.com · {esc(week)} 주 · AI 6곳</p>
  <h1>1위 선물</h1>
  <p class="lede">누구에게 드릴지 고르면, <br class="m">AI 6곳이 가장 많이 부른 <strong>선물 1위</strong>를 찾아드립니다.</p>
  <p class="sub">어머니·아버지·배우자·아이·친구·선생님·집들이 — 실제로 AI에게 물은 36개 질문의 답에서 골랐습니다.</p>
  <figure class="hero-art"><img src="assets/img/hero.jpg" alt="스케치북에 할아버지와 손녀의 캐리커처가 그려져 있다" width="1200" height="675" loading="lazy"></figure>
</section>

<section id="people" class="people">
  <h2>누구에게 드리나요?</h2>
  <div class="people-list">
    {''.join(cards)}
  </div>
</section>

{facts}

<section class="how">
  <h2>어떻게 골랐나</h2>
  <p>GenRank.com은 ChatGPT, 네이버 AI 브리핑, 네이버 AI탭, Claude, Gemini, 구글 AI 개요 여섯 곳에 같은 질문을 매주 묻고, 답에 나온 브랜드를 세어 순위를 공개합니다. 1위 선물은 그 질문 가운데 '선물'로 이어지는 것들을 골라 관계별로 묶고, 4주간의 답(6곳×4주=24번)에서 가장 많이·높게 불린 이름을 앞에 세웠습니다.</p>
  <p><a href="about.html">방법과 출처 자세히 →</a></p>
</section>
'''
    return page("", f"1위 선물 — AI 6곳이 가장 많이 부른 선물 1위", "어머니·아버지·배우자·아이·친구·선생님·집들이. 누구에게 드릴지 고르면 GenRank.com이 AI 6곳에 실제로 물은 질문과 답에서 선물 1위를 찾아드립니다.", body, "index.html", "og/home.png")


def write_gift(rid, rec, qs_by_slug):
    picks_all = []
    rows = []
    for i, slug in enumerate(rec["questions"]):
        q = qs_by_slug.get(slug)
        if not q:
            continue
        p1 = q["picks"][0]
        alt = q["picks"][1:4]
        alt_txt = " · ".join(f"{esc(short_name(a['name'], 24))} <span>{a['mentions']}번</span>" for a in alt)
        picks_all.append({"q": q["text"], "name": p1["name"], "models": p1["models"], "mentions": p1["mentions"], "avg_rank": p1["avg_rank"], "url": q["genrank_url"], "slug": q["slug"]})
        rows.append(f'''<article class="answer" id="{esc(slug)}">
  <p class="q"><span class="qmark">Q.</span> {esc(q["text"])}</p>
  <p class="top"><span class="num">1</span><span class="pick">{esc(p1["name"])}</span></p>
  <p class="stat">{stat_line(p1)}</p>
  <p class="alts"><span>이어서</span> {alt_txt}</p>
  <p class="links"><a href="../q/{esc(slug)}.html">6곳의 답 살펴보기</a><span class="dot">·</span><a href="{esc(q["genrank_url"])}" rel="noopener">GenRank.com 원문</a><span class="dot">·</span><button class="copy-q" type="button" data-q="{esc(q["text"])}">질문 복사</button></p>
</article>''')

    others = "".join(f'<a href="{r["id"]}.html">{esc(r["name"])}</a>' for r in CFG["recipients"] if r["id"] != rid)
    body = f'''
<section class="gift-head">
  <p class="kicker"><a href="../index.html#people">누구에게</a> → {esc(rec["name"])}</p>
  <h1>{esc(rec["name"])}께 드리는 <span class="accent">선물 1위</span></h1>
  <p class="tag">{esc(rec["tagline"])}</p>
  <p class="sub">{esc(rec["blurb"])}</p>
</section>

<section class="answers">
  {''.join(rows)}
</section>

<section class="card-cta">
  <h2>이걸로 선물 카드 만들기</h2>
  <p>위 답 가운데 세 가지를 골라 <b>{esc(rec["name"])}께</b> 보여 줄 카드 한 장으로 만들어 드립니다.</p>
  <button type="button" class="btn primary" id="make-card">선물 카드 만들기</button>
  <p class="tiny">이미지로 저장하거나 문구를 복사해 카카오톡·문자로 보낼 수 있어요.</p>
</section>

<nav class="others">
  <span>다른 사람은</span> {others}
</nav>

<dialog id="card-dialog" class="card-dialog">
  <div class="card-inner">
    <canvas id="card-canvas" width="1080" height="1350" aria-label="{esc(rec["name"])} 선물 카드"></canvas>
    <div class="card-actions">
      <button type="button" class="btn primary" id="save-card">이미지 저장</button>
      <button type="button" class="btn" id="copy-card">문구 복사</button>
      <button type="button" class="btn" id="share-card" hidden>공유하기</button>
      <button type="button" class="btn quiet" id="close-card">닫기</button>
    </div>
    <p class="tiny" id="card-msg" role="status"></p>
  </div>
</dialog>
<script type="application/json" id="gift-data">{json.dumps({"name": rec["name"], "tagline": rec["tagline"], "picks": picks_all[:3], "week": WHEN}, ensure_ascii=False).replace("</", "<\\/")}</script>
'''
    title = f"{rec['name']}께 드리는 선물 1위 — AI 6곳이 가장 많이 부른 것 | 1위 선물"
    desc = f"{rec['name']}께 어떤 선물이 좋을까요? GenRank.com이 AI 6곳에 실제로 물은 {len(rec['questions'])}개 질문의 답에서, 4주간 가장 많이 불린 선물 1위를 모았습니다."
    return page("../", title, desc, body, f"gift/{rid}.html", f"og/{rid}.png")


def write_question(q, by_slug, recipients_of):
    picks = q["picks"]
    rows = []
    for p in picks[:6]:
        rows.append(f'''<tr>
  <td class="r">{p["rank"]}</td>
  <td class="n"><a href="https://www.genrank.com/ko-kr/e/{urllib.parse.quote(p["slug"])}" rel="noopener">{esc(p["name"])}</a></td>
  <td class="m">{p["mentions"]}<small>/24</small></td>
  <td class="m">{p["models"]}<small>/6곳</small></td>
  <td class="m">{p["avg_rank"]}</td>
</tr>''')
    resp = []
    for r in q["responses"]:
        cited = " · ".join(esc(d) for d in r["cited"]) if r["cited"] else ""
        resp.append(f'''<div class="resp">
  <p class="who">{esc(r["model"])}</p>
  <p class="ex">{esc(r["excerpt"])}</p>
  {f'<p class="cited">인용: {cited}</p>' if cited else ''}
</div>''')
    recs = " · ".join(f'<a href="../gift/{rid}.html">{esc(name)}</a>' for rid, name in recipients_of)
    body = f'''
<article class="question">
  <p class="kicker"><a href="../all.html">질문 전체</a> → {esc(q["week_start"])} 주</p>
  <h1>{esc(q["text"])}</h1>
  <p class="qmeta">GenRank.com이 AI 6곳에 실제로 물은 질문 · {esc(q["week_start"])} 주(방법론 v{esc(q["methodology_version"])}) · 최근 4주 {esc(q["from_week"])} ~ {esc(q["to_week"])} 집계</p>

  <h2>가장 많이 불린 이름</h2>
  <table class="rank">
    <thead><tr><th>순위</th><th>이름</th><th>언급</th><th>불러 준 AI</th><th>평균 순위</th></tr></thead>
    <tbody>{''.join(rows)}</tbody>
  </table>
  <p class="tiny">언급 = 6곳×4주(24번)의 답 가운데 그 이름이 나온 횟수. 평균 순위 = 그 답 안에서 불린 순서의 평균.</p>

  <h2>AI 6곳은 이렇게 답했습니다</h2>
  <div class="resps">{''.join(resp)}</div>
  <p class="links"><a href="{esc(q["genrank_url"])}" rel="noopener">GenRank.com에서 이 질문의 공식 순위 보기 →</a></p>

  <p class="where">이 질문은 {recs} 선물에 쓰였습니다.</p>
</article>
'''
    title = f"{q['text']} — AI 6곳의 답 | 1위 선물"
    desc = f"GenRank.com이 AI 6곳에 물은 「{q['text']}」의 답. 가장 많이 불린 이름은 {picks[0]['name']}({picks[0]['mentions']}번, 6곳 중 {picks[0]['models']}곳)."
    return page("../", title, desc, body, f"q/{q['slug']}.html", "og/home.png")


def write_all(qs, rec_names_of):
    rows = []
    for q in qs:
        p = q["picks"][0]
        recs = ", ".join(rec_names_of.get(q["slug"], []))
        rows.append(f'''<li>
  <a href="q/{esc(q["slug"])}.html">{esc(q["text"])}</a>
  <span class="who">{esc(short_name(p["name"], 26))} <small>· {esc(recs)}</small></span>
</li>''')
    body = f'''
<section class="all-head">
  <p class="kicker">{esc(qs[0]["week_start"])} 주 · {len(qs)}개 질문</p>
  <h1>질문 전체</h1>
  <p class="sub">1위 선물이 고른 36개 질문. 누르면 AI 6곳의 답과 가장 많이 불린 이름을 볼 수 있습니다.</p>
</section>
<ol class="all-list">
  {''.join(rows)}
</ol>
'''
    return page("", "질문 전체 — 1위 선물", "1위 선물이 쓴 GenRank.com 질문 36개 목록. 누르면 AI 6곳의 답과 가장 많이 불린 이름을 볼 수 있습니다.", body, "all.html", "og/home.png")


def write_about(qs):
    n = len(qs)
    body = f'''
<article class="about">
  <p class="kicker">방법</p>
  <h1>1위 선물은 이렇게 만듭니다</h1>
  <h2>1. 데이터는 어디서 오나</h2>
  <p>GenRank.com이 AI 6곳(ChatGPT, 네이버 AI 브리핑, 네이버 AI탭, Claude, Gemini, 구글 AI 개요)에 같은 질문을 매주 묻고, 답에 나온 브랜드를 세어 공개한 결과를 <b>GenRank.com API v2</b>(<code>/questions/results</code>)로 받아 씁니다. 이 사이트는 받은 응답을 <b>{esc(qs[0]["week_start"])} 주 스냅샷</b>으로 보관해 보여 주며, 새 주 측정이 나오면 다시 읽습니다.</p>
  <h2>2. 선물 질문은 어떻게 골랐나</h2>
  <p>GenRank.com에는 수천 개의 질문이 있습니다. 그중 '선물'로 이어지는 실제 질문 {n}개를 골라 어머니·아버지·배우자·아이·친구·선생님·집들이 일곱 관계로 묶었습니다. 질문 문장은 손대지 않고 GenRank.com에 올라간 그대로 씁니다.</p>
  <h2>3. 1위는 어떻게 정하나</h2>
  <p>각 질문의 최근 4주 셀 집계(6곳×4주=24번의 답)에서 <b>언급 횟수</b>가 많은 순, 같으면 <b>평균 순위</b>가 높은 순으로 세웠습니다. AI가 추천한 순위는 품질이나 판매 순위가 아니며, 브랜드를 깎아내리는 데 쓰지 않습니다.</p>
  <h2>4. 출처와 이용</h2>
  <p>모든 화면에 출처를 <b>GenRank.com</b>으로 밝히고, 데이터가 나온 질문·브랜드 페이지로 링크합니다. 데이터 이용 조건은 GenRank.com 이용약관 3조를 따릅니다.</p>
  <p class="links"><a href="https://www.genrank.com/ko-kr/contest" rel="noopener">GenRank.com 개발·영상 공모전 2027</a></p>
</article>
'''
    return page("", "만든 방법 — 1위 선물", "1위 선물이 GenRank.com API로 선물 질문을 고르고 1위를 세는 방법, 출처와 갱신 주기.", body, "about.html", "og/home.png")


def write_sitemap(paths):
    urls = "".join(f'  <url><loc>{BASE_URL}/{p}</loc></url>\n' for p in paths)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n'


def main():
    global WHEN
    if "--fetch" in sys.argv:
        fetch_snapshot()
    qs = build_data()
    if not qs:
        raise SystemExit("no question data")
    WHEN = qs[0]["week_start"] or ""
    qs_by_slug = {q["slug"]: q for q in qs}

    rec_names_of = {}
    for r in CFG["recipients"]:
        for s in r["questions"]:
            rec_names_of.setdefault(s, []).append(r["name"])

    (SITE / "gift").mkdir(parents=True, exist_ok=True)
    (SITE / "q").mkdir(parents=True, exist_ok=True)
    (SITE / "assets").mkdir(parents=True, exist_ok=True)
    (SITE / "og").mkdir(parents=True, exist_ok=True)

    paths = ["index.html", "all.html", "about.html"]
    (SITE / "index.html").write_text(write_index(qs), encoding="utf-8")
    (SITE / "all.html").write_text(write_all(qs, rec_names_of), encoding="utf-8")
    (SITE / "about.html").write_text(write_about(qs), encoding="utf-8")
    for r in CFG["recipients"]:
        (SITE / "gift" / f"{r['id']}.html").write_text(write_gift(r["id"], r, qs_by_slug), encoding="utf-8")
        paths.append(f"gift/{r['id']}.html")
    for q in qs:
        recs = [(r["id"], r["name"]) for r in CFG["recipients"] if q["slug"] in r["questions"]]
        (SITE / "q" / f"{q['slug']}.html").write_text(write_question(q, qs_by_slug, recs), encoding="utf-8")
        paths.append(f"q/{q['slug']}.html")
    (SITE / "sitemap.xml").write_text(write_sitemap(paths), encoding="utf-8")
    (SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n", encoding="utf-8")
    print(f"built {len(paths)} pages into {SITE}")


if __name__ == "__main__":
    main()
