# 1위 선물 — AI 6곳이 가장 많이 부른 선물 1위

**GenRank.com 개발·영상 공모전 2027 · 개발 트랙 출품작** (두비ALL)

- 배포 주소: **https://shindubi.github.io/dubi/genrank-gift/**
- 데이터: GenRank.com API v2 · 2026-12-20 주 스냅샷 (방법론 v7.2)
- 만든 사람: 두비ALL (신두비)

---

## 무엇인가

누구에게 드릴지 고르면, **AI 6곳(ChatGPT · 네이버 AI 브리핑 · 네이버 AI탭 · Claude · Gemini · 구글 AI 개요)이 가장 많이 부른 선물 1위**를 찾아드립니다.

GenRank.com은 여섯 AI에 같은 질문을 매주 묻고 답에 나온 브랜드를 세어 순위를 공개합니다. 1위 선물은 그 질문 가운데 '선물'로 이어지는 실제 질문 36개를 골라 일곱 관계(어머니 · 아버지 · 배우자 · 아이·손주 · 친구 · 선생님·은사 · 집들이·동료)로 묶고, 최근 4주 답에서 가장 많이·높게 불린 이름을 앞에 세웠습니다.

### 쓰는 순간

- 크리스마스·설날·생신을 앞두고 **부모님·배우자·아이·친구에게 무엇을 줄지** 막막할 때 엽니다.
- 관계를 고르면 7개 질문의 1위가 바로 보이고, 상위 3가지를 묶어 **'선물 카드'** 이미지(PNG)나 문구로 저장·공유할 수 있습니다.
- 궁금한 질문은 **'질문 복사'**로 내 ChatGPT·제미나이에 그대로 물어볼 수 있고, 6곳이 실제로 한 답과 인용 출처를 질문 페이지에서 볼 수 있습니다.

### 순위표 대시보드와 다른 점

- 순위를 표·차트로 다시 보여 주는 화면이 아니라, **'누구에게'에서 시작하는 결정 도우미**입니다.
- 질문을 우리가 지어내지 않고, **GenRank.com에 실제로 올라간 질문 문장 그대로** 씁니다: 「어르신에게 좋은 혈압계는?」 「선물하기 좋은 펜과 필기구는?」 「집들이 선물용 수건 세트 추천해 줘」 …
- 모든 숫자 옆에 **측정 주(2026-12-20)** 와 '6곳 중 N곳 · 24번 중 M번'을 붙이고, 데이터가 나온 **GenRank.com 질문·브랜드 페이지로 링크**합니다.
- AI가 추천한 순위를 품질이나 판매 순위처럼 쓰지 않습니다.

---

## 쓴 GenRank.com API 경로

| 경로 | 쓰임 |
| --- | --- |
| `GET https://www.genrank.com/api/v2/questions/results?slugs=<36개>&language=ko` | **사이트 데이터의 전부.** 36개 질문의 최신 결과(6개 AI 응답 원문·인용 출처·4주 셀 집계 `cells_4w`)를 읽어 `data/gift_questions_results.json`으로 저장 |
| `GET /categories?language=ko` | 질문을 고르는 탐색 단계(스크립트에서만, 사이트에 저장하지 않음) |
| `GET /categories/{key}/questions?language=ko` | 선물 질문 후보 찾기(탐색 단계) |
| `GET /regions`, `GET /runs` | 지역 지수·측정 주 확인(탐색 단계) |

- 브라우저는 GenRank API를 직접 부르지 않습니다(CORS 없음·키 노출 방지). 사이트는 **빌드 시점에 받아 둔 스냅샷**만 보여 줍니다.
- API 키는 저장소와 화면 어디에도 없습니다. 로컬에서는 환경변수 `GENRANK_API_KEY`, GitHub Actions에서는 secret `GENRANK_API_KEY`로만 씁니다.

---

## 실행 방법

```bash
# 저장된 스냅샷으로 정적 사이트(docs/) 다시 만들기
python3 build.py

# 새 주 측정을 다시 읽어 스냅샷을 갱신하고 사이트 다시 만들기
GENRANK_API_KEY=grk_... python3 build.py --fetch

# 공유 그림(og/*.png)·hero 그림 만들기 (선택, Pillow 필요)
python3 make_og.py

# 로컬 미리보기
python3 -m http.server --directory docs 8000
```

- 파이썬 3.11 이상. 사이트 생성은 표준 라이브러리만 씁니다(Pillow는 `make_og.py`에서만).
- 정적 사이트라서 GitHub Pages(main 브랜치 `/docs`)에 그대로 올라갑니다.

### 주간 갱신

한국어 지수는 일요일 00:00 KST에 새 주가 시작되고, 그날 측정 실행이 끝나면(일요일 오전) 순위가 확정됩니다(GenRank `/runs` 기준).
새 주가 나오면 `python3 build.py --fetch` 로 스냅샷과 `docs/`를 다시 만들면 됩니다. 자동으로 돌리려면 GitHub Actions secret 에 `GENRANK_API_KEY` 를 넣고 아래 workflow(매주 월요일 07:00 KST)를 추가합니다.

```yaml
on:
  schedule:
    - cron: '0 22 * * 0'   # Sunday 22:00 UTC = Monday 07:00 KST
  workflow_dispatch:
permissions:
  contents: write
jobs:
  refresh:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: '3.12' }
      - run: python3 build.py --fetch
        env: { GENRANK_API_KEY: '${{ secrets.GENRANK_API_KEY }}' }
      - run: |
          git config user.name "github-actions[bot]"
          git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
          git add data docs
          git diff --cached --quiet || (git commit -m "chore: weekly GenRank snapshot refresh" && git push)
```

---

## 1위를 세는 방법

1. 각 질문의 `cells_4w`(최근 4주, 6곳×4주 = 24번의 답)에서 **지금 패널 6개 모델**의 셀만 골라 냅니다(기간 중 별도로 측정된 표면은 제외).
2. 이름별 **언급 횟수 합계**가 많은 순 → 같으면 **평균 순위**가 높은 순으로 정렬합니다.
3. 화면에는 `6곳 중 N곳이 언급 · 4주 24번 중 M번 · 평균 x위`로 풀어 씁니다.
4. '질문 복사'·GenRank 원문 링크로 **AI 6곳의 답 원문과 공식 순위**를 그대로 확인할 수 있습니다.

> AI가 추천한 순위는 품질·판매 순위가 아닙니다. 1위 선물은 이름을 깎아내리는 데 데이터를 쓰지 않습니다.

---

## 파일 구조

이 폴더(`shindubi/dubi` 저장소의 `genrank-gift/`)가 그대로 GitHub Pages(`https://shindubi.github.io/dubi/genrank-gift/`)로 배포됩니다. `build.py` 는 이 폴더에 `index.html` 이하를 다시 만듭니다.

```
build.py               정적 사이트 생성기 (스냅샷 → docs/)
make_og.py             공유 그림(og/*.png) 생성 (Pillow)
gift_config.json       관계(7) → GenRank 질문(36) 큐레이션
data/
  gift_questions_results.json   GenRank API v2 /questions/results 스냅샷
  meta.json                     마지막 --fetch 시각·남은 한도(선택)
docs/                  GitHub Pages 배포본
  index.html · all.html · about.html
  gift/{mom,dad,spouse,kid,friend,teacher,home}.html
  q/{질문 slug}.html  (36장)
  assets/ (style.css · app.js · favicon.svg · img/hero.jpg)
  og/ (home.png · 관계별 6장)
  sitemap.xml · robots.txt
```

## 검색 노출

- 모든 페이지가 첫 HTML에 내용을 담은 정적 생성(SSG)입니다. `robots.txt` 허용, `noindex` 없음.
- 페이지마다 그 내용에 맞는 `<title>` · `meta description` · `og:image` · `canonical`.
- 관계 7쪽(`gift/{id}.html`)과 질문 36쪽(`q/{slug}.html`)이 각각 따로 열리는 주소를 가집니다. `sitemap.xml` 포함.

## 디자인 메모

- 종이·먹·인주(붉은 1번)·금색 활자의 인쇄물 결. 그림자는 얇게, 강조색은 한 곳에만.
- 목록은 상자 격자 대신 괘선으로 나눈 세로 편집 레이아웃. 아이콘 이모지·보라 그라데이션·색 띠 카드 없음.
- 모바일(390px)·PC(1280px)에서 같은 읽기 흐름.

## 출처·크레딧

- 데이터: **GenRank.com** (https://www.genrank.com) — 이용약관 3조에 따라 출처를 밝히고 질문·브랜드 페이지로 링크하며 사용했습니다.
- 첫 화면 삽화(`docs/assets/img/hero.jpg`): 이 프로젝트에서 AI로 새로 생성한 그림(Google Flow Nano Banana 3 · 이미지 생성 도구).
- 질문 큐레이션·화면·코드: 두비ALL.
