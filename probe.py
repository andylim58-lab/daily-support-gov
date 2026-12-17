# 임시 진단 (확인 후 삭제)
import re, requests
from bs4 import BeautifulSoup
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"}
u = "https://www.kodma.or.kr/bid/list.do?bidSn=&key=2409240030&sc_detailAt=&pageIndex=1&orderBy=regYmd+desc&sc_bidMthdCd=&sc=&sw="
r = requests.get(u, headers=UA, timeout=30)
print("status", r.status_code, len(r.text))
s = BeautifulSoup(r.text, "html.parser")
print("title:", s.title.get_text() if s.title else None)
for sel in ["table tbody tr", "ul.board_list li", "div.board-list li", "li"]:
    print(sel, len(s.select(sel)))
for tr in s.select("table tbody tr")[:3]:
    print("----"); print(re.sub(r"\s+", " ", str(tr))[:1200])
if not s.select("table tbody tr"):
    body = s.find("body")
    print(re.sub(r"\s+", " ", str(body))[:4000])
