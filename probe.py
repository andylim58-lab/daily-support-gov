# 임시 진단 스크립트 (확인 후 삭제 예정)
import time, re, requests
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
print("=== 1. 단순 접속 테스트 (requests) ===")
for u in [
    "http://www.kocca.kr/xml/rss/rss_pims.xml",
    "https://www.kocca.kr/kocca/pims/list.do?menuNo=204104",
    "https://www.bizinfo.go.kr/sii/siia/selectSIIA200List.do",
    "https://www.bizinfo.go.kr/uss/rss/bizinfoApi.do",
    "https://www.mss.go.kr/site/smba/ex/bbs/List.do?cbIdx=310",
    "https://www.k-startup.go.kr/web/contents/bizpbanc-ongoing.do",
    "https://fanfandaero.kr/portal/v2/preSprtBizPbanc.do",
]:
    t = time.time()
    try:
        r = requests.get(u, headers={"User-Agent": UA}, timeout=25)
        print(f"[{r.status_code}] {time.time()-t:.1f}s {len(r.content)}B {u}")
        print("    ", re.sub(r"\s+", " ", r.text[:300]))
    except Exception as e:
        print(f"[ERR] {time.time()-t:.1f}s {u} -> {type(e).__name__}: {str(e)[:120]}")

o = Options()
for a in ["--headless=new", "--no-sandbox", "--disable-dev-shm-usage", "--window-size=1920,1080", f"user-agent={UA}"]:
    o.add_argument(a)
o.binary_location = "/usr/bin/google-chrome"
d = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=o)
d.set_page_load_timeout(40)

def dump(url, wait=6):
    print(f"\n=== 2. 구조 확인: {url}")
    try:
        d.get(url)
    except Exception as e:
        print("  로드 오류:", str(e)[:120])
    time.sleep(wait)
    links = d.find_elements(By.CSS_SELECTOR, "a")
    shown = 0
    for a in links:
        txt = a.text.strip().replace("\n", " ")
        if len(txt) < 12:
            continue
        try:
            p = a.find_element(By.XPATH, "./..")
            gp = p.find_element(By.XPATH, "./..")
            path = f"{gp.tag_name}.{gp.get_attribute('class')} > {p.tag_name}.{p.get_attribute('class')} > a.{a.get_attribute('class')}"
        except Exception:
            path = "?"
        print(f"  [{path}] {txt[:70]} | href={str(a.get_attribute('href'))[:120]} | onclick={str(a.get_attribute('onclick'))[:80]}")
        shown += 1
        if shown >= 25:
            break

dump("https://fanfandaero.kr/portal/v2/preSprtBizPbanc.do")
dump("https://www.k-startup.go.kr/web/contents/bizpbanc-ongoing.do")
dump("https://www.kised.or.kr/board.es?mid=a10303000000&bid=0005")
d.quit()
