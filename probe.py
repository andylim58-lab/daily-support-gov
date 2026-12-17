# 임시 진단 2
import re, json, requests
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
B = "https://nxt.nipa.kr"
U = B + "/pkg/bms/ann/ann2110/getOnload.do"
ss = requests.Session(); ss.headers["User-Agent"] = UA
r = ss.get(U, timeout=30)
t = r.text
for m in re.finditer(r"getList\.do", t):
    print("=== context"); print(re.sub(r"[ \t]+", " ", t[max(0, m.start()-1500): m.start()+1200]))
    break
i = t.find("ann2111/getOnload.do")
print("=== view context"); print(re.sub(r"[ \t]+", " ", t[max(0, i-800): i+400]))
for data in [{}, {"pageIndex": "1"}, {"currentPage": "1", "recordCountPerPage": "10"}]:
    for kind in ["form", "json"]:
        try:
            h = {"Referer": U, "X-Requested-With": "XMLHttpRequest"}
            rr = ss.post(B + "/pkg/bms/ann/ann2110/getList.do", data=data if kind == "form" else None,
                         json=data if kind == "json" else None, headers=h, timeout=30)
            print(f"POST {kind} {data} -> {rr.status_code} {len(rr.text)} {rr.headers.get('content-type')}")
            print("   ", rr.text[:1500])
        except Exception as e:
            print("ERR", e)
