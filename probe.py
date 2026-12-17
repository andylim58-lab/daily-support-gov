# 임시 진단 (확인 후 삭제)
import re, json, time, requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
U = "https://nxt.nipa.kr/pkg/bms/ann/ann2110/getOnload.do"
r = requests.get(U, headers={"User-Agent": UA}, timeout=30)
print("requests", r.status_code, len(r.text))
s = BeautifulSoup(r.text, "html.parser")
print("tr", len(s.select("table tbody tr")))
for sc in s.find_all("script"):
    t = sc.get_text()
    for m in re.findall(r"[\"'](/[^\"']+\.do)[\"']", t):
        print("  script url:", m)
o = Options()
for a in ["--headless=new", "--no-sandbox", "--disable-dev-shm-usage", "--window-size=1920,1080", f"user-agent={UA}"]:
    o.add_argument(a)
o.binary_location = "/usr/bin/google-chrome"
o.set_capability("goog:loggingPrefs", {"performance": "ALL"})
d = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=o)
d.set_page_load_timeout(45)
try:
    d.get(U)
except Exception as e:
    print("load err", str(e)[:100])
time.sleep(8)
print("title", d.title)
for log in d.get_log("performance"):
    m = json.loads(log["message"])["message"]
    if m.get("method") == "Network.requestWillBeSent":
        rq = m["params"]["request"]
        if rq["method"] == "POST" or ".do" in rq["url"] or "json" in rq["url"]:
            print("XHR", rq["method"], rq["url"][:150], (rq.get("postData") or "")[:300])
rows = d.find_elements(By.CSS_SELECTOR, "table tbody tr")
print("rows", len(rows))
for row in rows[:3]:
    print("----", row.text.replace("\n", " | ")[:200])
    print(re.sub(r"\s+", " ", row.get_attribute("outerHTML"))[:900])
if not rows:
    for el in d.find_elements(By.CSS_SELECTOR, "li, .list, .item")[:0]:
        pass
    print(re.sub(r"\s+", " ", d.find_element(By.TAG_NAME, "body").text)[:1500])
d.quit()
