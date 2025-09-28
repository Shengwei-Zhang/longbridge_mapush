# test_longport.py
from src.longport_client import build_lp_client

if __name__ == "__main__":
    client = build_lp_client()
    qc = client.qc
    resp = qc.quote(["700.HK"])   # 或者 qc.quote_quote(["700.HK"])
    print("=== type(resp) ===", type(resp))
    print("=== dir(resp) ===", dir(resp))
    if hasattr(resp, "quotes"):
        print("=== type(resp.quotes) ===", type(resp.quotes))
        print("=== sample ===", resp.quotes[0])
