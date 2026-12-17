# 임시 진단 (확인 후 삭제)
import re, requests
from bs4 import BeautifulSoup
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"}
u = "https://www.kodma.or.kr/bid/list.do?bidSn=&key=2409240030&sc_detailAt=&pageIndex=1&orderBy=regYmd+desc&sc_bidMthdCd=&sc=&sw="
r = requests.get(u, headers=UA, timeout=30)
print("status", r.status_code, len(r.text))
s = BeautifulSoup(r.text, "html.parser")
print("title:", s.title.get_text() if s.title else None)

links=[a for a in s.select("a") if "bidSn" in str(a) or "view" in (a.get("href") or "") or "fn_" in (a.get("href") or "")+(a.get("onclick") or "")]
print("후보 링크", len(links))
for a in links[:4]:
    box=a
    for _ in range(3):
        if box.parent: box=box.parent
    print("----"); print(re.sub(r"\s+"," ",str(box))[:1500])
i=r.text.find("총")
print("=== 본문 일부"); print(re.sub(r"\s+"," ",r.text[r.text.find('<main') if '<main' in r.text else r.text.find('id="content"'):])[:3500])
