# 임시 진단 스크립트 2 (확인 후 삭제 예정)
import re, requests
from bs4 import BeautifulSoup
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"}
def show(name, url, sel, n=3, raw=900):
    print(f"\n===== {name}: {url}")
    try:
        r = requests.get(url, headers=UA, timeout=30); r.encoding = r.apparent_encoding if not r.encoding or r.encoding.lower()=="iso-8859-1" else r.encoding
        s = BeautifulSoup(r.text, "html.parser")
        items = s.select(sel)
        print(f"status={r.status_code} '{sel}' -> {len(items)}개")
        for it in items[:n]:
            print("----"); print(re.sub(r"\s+", " ", str(it))[:raw])
    except Exception as e:
        print("ERR", e)
show("중기부", "https://www.mss.go.kr/site/smba/ex/bbs/List.do?cbIdx=310", "table tbody tr")
show("기업마당", "https://www.bizinfo.go.kr/sii/siia/selectSIIA200View.do", "table tbody tr")
show("기업마당 RSS", "https://www.bizinfo.go.kr/uss/rss/bizinfoApi.do", "channel", 1, 700)
show("콘진원", "https://www.kocca.kr/kocca/pims/list.do?menuNo=204104", "table tbody tr")
show("콘진원(대안)", "https://www.kocca.kr/kocca/pims/list.do?menuNo=204104", "ul li a[href*='pims/view']", 3, 600)
show("콘진원 RSS", "http://www.kocca.kr/xml/rss/rss_pims.xml", "item", 2, 600)
show("K-Startup", "https://www.k-startup.go.kr/web/contents/bizpbanc-ongoing.do", "div.middle", 3, 1500)
show("판판대로", "https://fanfandaero.kr/portal/v2/preSprtBizPbanc.do", "a.txt-title", 2, 300)
r = requests.get("https://fanfandaero.kr/portal/v2/preSprtBizPbanc.do", headers=UA, timeout=30)
s = BeautifulSoup(r.text, "html.parser")
for a in s.select("a.txt-title")[:2]:
    box = a
    for _ in range(5):
        box = box.parent
    print("---- 판판대로 상위 블록:"); print(re.sub(r"\s+", " ", str(box))[:1500])
