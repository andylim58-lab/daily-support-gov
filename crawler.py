import time
import re
import json
import os
from datetime import datetime, timedelta

import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager

# ── 날짜 기준 ────────────────────────────────────────────────
today = datetime.today()
cutoff_date = (today - timedelta(days=30)).strftime("%Y-%m-%d")
today_str = today.strftime("%Y-%m-%d")

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
HEADERS = {"User-Agent": UA}

new_data = []

# ── 키워드 필터 ──────────────────────────────────────────────
KEYWORDS = [
    '마케팅', '디지털마케팅', '온라인마케팅', '광고', '홍보', '판로', '판로개척',
    '유통', '온라인판로', '쇼핑몰', '라이브커머스', '콘텐츠', '브랜딩',
    '미디어', '방송', 'TV', 'CTV', 'OTT', '영상', 'SNS', '인플루언서',
    'AI마케팅', '데이터마케팅', '퍼포먼스', '전자상거래'
]

def is_relevant(title):
    title_lower = title.lower()
    return any(k.lower() in title_lower for k in KEYWORDS)

# ── 날짜 정규화 ──────────────────────────────────────────────
def normalize_date(text):
    matches = re.findall(r'\d{2,4}[-./]\d{1,2}[-./]\d{1,2}', text or "")
    results = []
    for d in matches:
        parts = re.split(r'[-./]', d)
        if len(parts) == 3:
            y, m, dd = parts
            if len(y) == 2:
                y = "20" + y
            results.append(f"{y}-{m.zfill(2)}-{dd.zfill(2)}")
    return sorted(list(set(results)))

def clean(text):
    return re.sub(r"\s+", " ", text or "").strip()

# ── 수집 결과 기록 (사이트별 진단 로그) ──────────────────────
stats = {}

def add(source, title, post_date, deadline, url):
    """필터(키워드·30일 이내)를 통과하면 new_data에 추가하고, 사이트별 통계를 남긴다."""
    st = stats.setdefault(source, {"읽음": 0, "키워드제외": 0, "기간제외": 0, "수집": 0})
    st["읽음"] += 1
    title = clean(title)
    if not title or not is_relevant(title):
        st["키워드제외"] += 1
        return
    post_date = post_date or today_str
    if post_date < cutoff_date:
        st["기간제외"] += 1
        return
    st["수집"] += 1
    new_data.append({"title": title, "source": source, "post_date": post_date,
                     "deadline": deadline or "상세확인", "url": url})

def get_soup(url, tries=4):
    """접속이 일시적으로 끊기는 사이트가 있어 최대 4번까지 다시 시도한다."""
    for i in range(tries):
        try:
            r = requests.get(url, headers=HEADERS, timeout=(20, 40))
            r.raise_for_status()
            return BeautifulSoup(r.text, "html.parser")
        except Exception as e:
            if i == tries - 1:
                raise
            print(f"   · 접속 재시도 {i + 1}/{tries - 1} ({type(e).__name__})")
            time.sleep(10 * (i + 1))

def run(name, func):
    print(f"🔎 {name} 수집 중...")
    try:
        func()
    except Exception as e:
        print(f"   ⚠️ {name} 오류: {type(e).__name__}: {str(e)[:200]}")
    st = stats.get(name, {"읽음": 0})
    print(f"   ↳ [{name}] " + ", ".join(f"{k} {v}" for k, v in st.items()))
    if st.get("읽음", 0) == 0:
        print(f"   ❗ [{name}] 목록을 하나도 읽지 못했습니다. 사이트 구조 변경 또는 접속 문제를 확인하세요.")

# ── 1. 중소벤처기업부 (사업공고) ─────────────────────────────
def crawl_mss():
    for page in range(1, 4):
        s = get_soup(f"https://www.mss.go.kr/site/smba/ex/bbs/List.do?cbIdx=310&pageIndex={page}")
        for tr in s.select("table tbody tr"):
            a = tr.select_one("td.subject a")
            if not a:
                continue
            title = a.get("title") or a.get_text()
            m = re.search(r"doBbsFView\('(\d+)','(\d+)'", tr.get("onclick", ""))
            url = (f"https://www.mss.go.kr/site/smba/ex/bbs/View.do?cbIdx={m.group(1)}&bcIdx={m.group(2)}"
                   if m else "https://www.mss.go.kr/site/smba/ex/bbs/List.do?cbIdx=310")
            # 등록일: 제목 칸 밖의 날짜만 있는 칸
            post_date = None
            for td in tr.find_all("td", recursive=False):
                t = clean(td.get_text())
                if re.fullmatch(r"\d{4}[-.]\d{1,2}[-.]\d{1,2}", t):
                    post_date = normalize_date(t)[0]
            period = ""
            for dl in tr.select("div.tableInfoBox dl"):
                if "신청기간" in dl.get_text():
                    period = clean(dl.dd.get_text()) if dl.dd else ""
            ds = normalize_date(period)
            add("중기부", title, post_date, ds[-1] if ds else (period or "상세확인"), url)

# ── 2. 기업마당 (지원사업 공고) ──────────────────────────────
def crawl_bizinfo():
    for page in range(1, 7):
        s = get_soup(f"https://www.bizinfo.go.kr/sii/siia/selectSIIA200View.do?rows=15&cpage={page}")
        for tr in s.select("table tbody tr"):
            tds = tr.find_all("td", recursive=False)
            a = tr.select_one("td a")
            if not a or len(tds) < 7:
                continue
            url = "https://www.bizinfo.go.kr" + a["href"] if a.get("href", "").startswith("/") else a.get("href")
            post = normalize_date(tds[6].get_text())
            period = normalize_date(tds[3].get_text())
            add("기업마당", a.get_text(), post[0] if post else None,
                period[-1] if period else clean(tds[3].get_text()), url)

# ── 3. 한국콘텐츠진흥원 ─────────────────────────────────────
def crawl_kocca():
    for page in range(1, 4):
        s = get_soup(f"https://www.kocca.kr/kocca/pims/list.do?menuNo=204104&pageIndex={page}")
        rows = s.select("table tbody tr")
        if not rows:
            break
        for tr in rows:
            a = tr.select_one("td a")
            if not a:
                continue
            post = normalize_date(clean(tr.select_one("td[data-label='공고일']").get_text()) if tr.select_one("td[data-label='공고일']") else "")
            per_td = tr.select_one("td[data-label='접수기간']")
            period = normalize_date(per_td.get_text()) if per_td else []
            add("콘진원", a.get_text(), post[0] if post else None,
                period[-1] if period else "상세확인", "https://www.kocca.kr" + a["href"])

# ── 4. K-Startup (창업진흥원 운영 창업지원포털) ──────────────
def crawl_kstartup():
    base = "https://www.k-startup.go.kr/web/contents/bizpbanc-ongoing.do"
    for page in range(1, 4):
        s = get_soup(f"{base}?page={page}")
        boxes = s.select("div.middle")
        if not boxes:
            break
        for mid in boxes:
            a = mid.select_one("a")
            tit = mid.select_one("p.tit")
            if not a or not tit:
                continue
            m = re.search(r"go_view\((\d+)\)", a.get("href", ""))
            url = f"{base}?schM=view&pbancSn={m.group(1)}" if m else base
            item = mid.find_parent("li") or mid.parent
            text = clean(item.get_text(" "))
            reg = re.search(r"등록일자\s*(\d{4}-\d{2}-\d{2})", text)
            end = re.search(r"마감일자\s*(\d{4}-\d{2}-\d{2})", text)
            add("K-Startup", tit.get_text(), reg.group(1) if reg else None,
                end.group(1) if end else "상세확인", url)

# ── 5. 한국중소벤처기업유통원 (입찰정보) ──────────────────────
def crawl_kodma():
    for page in range(1, 4):
        s = get_soup("https://www.kodma.or.kr/bid/list.do?key=2409240030"
                     f"&pageIndex={page}&orderBy=regYmd+desc")
        rows = [r for r in s.select("div.list-row") if "table-title" not in (r.get("class") or [])]
        if not rows:
            break
        for row in rows:
            a = row.select_one("div.title a")
            if not a:
                continue
            m = re.search(r"goView\('(\d+)'\)", a.get("onclick", ""))
            bid = m.group(1) if m else ""
            url = (f"https://www.kodma.or.kr/bid/view.do?bidSn={bid}&key=2409240030"
                   if bid else "https://www.kodma.or.kr/bid/list.do?key=2409240030")
            # 공고번호 앞 6자리가 등록일(YYMMDD)
            post_date = None
            if len(bid) >= 6:
                post_date = f"20{bid[0:2]}-{bid[2:4]}-{bid[4:6]}"
            end = row.select_one("div.date")
            prog = row.select_one("div.progress")
            # 이미 마감된 입찰은 제외
            if prog and "마감" in prog.get_text():
                stats.setdefault("중소기업유통원", {"읽음": 0, "키워드제외": 0, "기간제외": 0, "수집": 0})
                stats["중소기업유통원"]["읽음"] += 1
                stats["중소기업유통원"]["기간제외"] += 1
                continue
            deadline = clean(end.get_text()) if end else "상세확인"
            if prog and clean(prog.get_text()):
                deadline = f"{deadline} ({clean(prog.get_text())})"
            # 기관명(중소벤처기업'유통'원) 때문에 '유통' 키워드가 잘못 걸리지 않도록 기관명을 빼고 판단
            title = clean(a.get_text())
            if not is_relevant(re.sub(r"(한국)?중소벤처기업유통원", "", title)):
                stats.setdefault("중소기업유통원", {"읽음": 0, "키워드제외": 0, "기간제외": 0, "수집": 0})
                stats["중소기업유통원"]["읽음"] += 1
                stats["중소기업유통원"]["키워드제외"] += 1
                continue
            add("중소기업유통원", title, post_date, deadline, url)

# ── 6. NIPA 사업관리시스템 (nxt.nipa.kr 사업공고) ─────────────
def crawl_nipa_nxt():
    page = "https://nxt.nipa.kr/pkg/bms/ann/ann2110/getOnload.do"
    ss = requests.Session()
    ss.headers["User-Agent"] = UA
    ss.get(page, timeout=(20, 40))  # 세션 쿠키 받기
    r = ss.post("https://nxt.nipa.kr/pkg/bms/ann/ann2110/getList.do",
                headers={"Referer": page, "X-Requested-With": "XMLHttpRequest"}, timeout=(20, 60))
    r.raise_for_status()
    # 응답 형식: ▦dg_list_ann▩[ {...}, {...} ] (전체 공고가 한 번에 내려옴)
    i = r.text.find("dg_list_ann")
    if i < 0:
        raise ValueError("공고 목록(dg_list_ann)을 찾지 못함")
    items, _ = json.JSONDecoder().raw_decode(r.text[r.text.find("[", i):])
    for it in items:
        status = clean(it.get("BSNS_ANNC_RCPT_STAT_NM", ""))
        end = normalize_date(it.get("BSNS_ANNC_RCPT_TO_DE", "") or it.get("BSNS_ANNC_TO_DT", ""))
        deadline = end[0] if end else "상세확인"
        if status:
            deadline = f"{deadline} ({status})"
        add("NIPA사업관리", it.get("BSNS_ANNC_NM", ""), (it.get("BSNS_ANNC_FRM_DT") or "")[:10] or None,
            deadline, page)

# ── 7. NIPA (정보통신산업진흥원) · 8. 판판대로: 브라우저 필요 ──
def make_driver():
    o = Options()
    for arg in ["--headless=new", "--no-sandbox", "--disable-dev-shm-usage",
                "--window-size=1920,1080", f"user-agent={UA}"]:
        o.add_argument(arg)
    o.binary_location = "/usr/bin/google-chrome"
    d = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=o)
    d.set_page_load_timeout(45)
    return d

driver = None

def browser_get(url, wait=4):
    try:
        driver.get(url)
    except Exception as e:
        print(f"   · 페이지 로드 시간 초과(내용은 계속 확인): {str(e)[:80]}")
    time.sleep(wait)

def crawl_nipa():
    for page in range(1, 4):
        browser_get(f"https://www.nipa.kr/home/2-2?curPage={page}", 3)
        for row in driver.find_elements(By.CSS_SELECTOR, "table tbody tr"):
            cols = row.find_elements(By.TAG_NAME, "td")
            if len(cols) < 3:
                continue
            try:
                a = row.find_element(By.CSS_SELECTOR, "td a")
            except Exception:
                continue
            post = normalize_date(cols[-1].text)
            add("NIPA", a.text, post[0] if post else None, clean(cols[1].text) or "상세확인",
                a.get_attribute("href") or "https://www.nipa.kr/home/2-2")

def crawl_fanfan():
    url = "https://fanfandaero.kr/portal/v2/preSprtBizPbanc.do"
    browser_get(url, 6)
    links = driver.find_elements(By.CSS_SELECTOR, "a.txt-title")
    for a in links:
        text = ""
        try:
            box = a.find_element(By.XPATH, "./ancestor::li[1]")
            text = box.text
        except Exception:
            pass
        ds = normalize_date(text)
        add("판판대로", a.text, None, ds[-1] if ds else "상세확인", url)

# ── 실행 ─────────────────────────────────────────────────────
run("중기부", crawl_mss)
run("기업마당", crawl_bizinfo)
run("콘진원", crawl_kocca)
run("K-Startup", crawl_kstartup)
run("중소기업유통원", crawl_kodma)
run("NIPA사업관리", crawl_nipa_nxt)
try:
    driver = make_driver()
    run("NIPA", crawl_nipa)
    run("판판대로", crawl_fanfan)
finally:
    if driver:
        driver.quit()

print(f"✅ 오늘 신규 수집: {len(new_data)}건")

# ── 누적 데이터 로드 및 병합 ─────────────────────────────────
HISTORY_FILE = "history.json"

if os.path.exists(HISTORY_FILE):
    with open(HISTORY_FILE, "r", encoding="utf-8") as f:
        history = json.load(f)
else:
    history = []

# 제목 기준 중복 판단 (공백 차이는 무시)
def title_key(title):
    # 띄어쓰기·끝의 '공고' 차이는 같은 공고로 본다 (사이트마다 제목 끝을 다르게 표기)
    k = re.sub(r"\s+", "", title)
    return re.sub(r"(공고)+$", "", k)

# 기존 누적 데이터 중복 정리: 같은 제목은 가장 먼저 수집된(공고일이 가장 이른) 1건만 유지
deduped = {}
for item in sorted(history, key=lambda x: x["post_date"]):
    k = title_key(item["title"])
    if k not in deduped:
        deduped[k] = item
removed = len(history) - len(deduped)
history = list(deduped.values())
if removed:
    print(f"🧹 기존 중복 제거: {removed}건")

existing_keys = set(deduped.keys())
added = 0
for item in new_data:
    key = title_key(item["title"])
    if key not in existing_keys:
        history.append(item)
        existing_keys.add(key)
        added += 1

print(f"✅ 신규 추가: {added}건 / 누적 총 {len(history)}건")
history.sort(key=lambda x: x["post_date"], reverse=True)

with open(HISTORY_FILE, "w", encoding="utf-8") as f:
    json.dump(history, f, ensure_ascii=False, indent=2)

# ── index.html 생성 ──────────────────────────────────────────
PER_PAGE = 20
all_rows_js = json.dumps(history, ensure_ascii=False)

html_content = f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>지원사업 통합 공고 (마케팅·판로·광고)</title>
  <style>
    body {{ font-family: sans-serif; padding: 20px; max-width: 1200px; margin: 0 auto; }}
    h1 {{ font-size: 1.4rem; }}
    .meta {{ color: #888; font-size: 0.85rem; margin-bottom: 12px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.9rem; }}
    th, td {{ border: 1px solid #ddd; padding: 8px 10px; text-align: left; }}
    th {{ background: #f2f2f2; white-space: nowrap; }}
    tr:hover {{ background: #f9f9f9; }}
    a {{ color: #0070f3; text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    .pagination {{ margin-top: 20px; display: flex; flex-wrap: wrap; gap: 6px; }}
    .pagination button {{
      padding: 6px 12px; border: 1px solid #ddd; background: #fff;
      cursor: pointer; border-radius: 4px; font-size: 0.85rem;
    }}
    .pagination button.active {{
      background: #0070f3; color: #fff; border-color: #0070f3; font-weight: bold;
    }}
    .pagination button:hover:not(.active) {{ background: #f0f0f0; }}
  </style>
</head>
<body>
  <h1>📅 지원사업 통합 공고 (마케팅·판로·광고)</h1>
  <p class="meta">마지막 업데이트: {today_str} | 누적 총 <span id="total"></span>건</p>
  <table>
    <thead>
      <tr>
        <th>번호</th><th>제목</th><th>출처</th><th>공고일</th><th>마감일</th><th>링크</th>
      </tr>
    </thead>
    <tbody id="tableBody"></tbody>
  </table>
  <div class="pagination" id="pagination"></div>

  <script>
    const data = {all_rows_js};
    const PER_PAGE = {PER_PAGE};
    let currentPage = 1;

    document.getElementById("total").textContent = data.length;

    function renderTable(page) {{
      currentPage = page;
      const start = (page - 1) * PER_PAGE;
      const slice = data.slice(start, start + PER_PAGE);
      document.getElementById("tableBody").innerHTML = slice.map((item, i) => `
        <tr>
          <td>${{start + i + 1}}</td>
          <td>${{item.title}}</td>
          <td>${{item.source}}</td>
          <td>${{item.post_date}}</td>
          <td>${{item.deadline}}</td>
          <td><a href="${{item.url}}" target="_blank">링크</a></td>
        </tr>
      `).join("");
      renderPagination();
    }}

    function renderPagination() {{
      const totalPages = Math.ceil(data.length / PER_PAGE);
      const groupSize = 10;
      const groupStart = Math.floor((currentPage - 1) / groupSize) * groupSize + 1;
      const groupEnd = Math.min(groupStart + groupSize - 1, totalPages);
      let html = "";
      if (groupStart > 1) {{
        html += `<button onclick="renderTable(${{groupStart - 1}})">◀ 이전</button>`;
      }}
      for (let p = groupStart; p <= groupEnd; p++) {{
        html += `<button class="${{p === currentPage ? 'active' : ''}}" onclick="renderTable(${{p}})">${{p}}</button>`;
      }}
      if (groupEnd < totalPages) {{
        html += `<button onclick="renderTable(${{groupEnd + 1}})">다음 ▶</button>`;
      }}
      document.getElementById("pagination").innerHTML = html;
    }}

    renderTable(1);
  </script>
</body>
</html>"""

with open("index.html", "w", encoding="utf-8") as f:
    f.write(html_content)

print("✅ index.html 저장 완료")
