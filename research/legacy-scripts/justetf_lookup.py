#!/usr/bin/env python3
"""Fetch ISIN master data (name, TER, fund size, fund currency, listings) from justETF profile pages.
Usage: justetf_lookup.py ISIN [ISIN...]"""
import re, sys, subprocess
def get(isin):
    h = subprocess.run(["curl","-s","-m","30","-A","Mozilla/5.0",f"https://www.justetf.com/en/etf-profile.html?isin={isin}"],capture_output=True,text=True).stdout
    t = re.sub(r'<script.*?</script>|<style.*?</style>','',h,flags=re.S)
    title = re.search(r'<title>(.*?)</title>',h,re.S)
    s = re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',t))
    out = {"isin":isin,"title":title.group(1).strip() if title else None}
    for k,pat in [("ter",r'Total expense ratio ([\d.]+% p\.a\.)'),("size",r'Fund size (EUR [\d,]+ m)'),
                  ("fund_ccy",r'Fund currency (\w+)'),("index",r'Index ([^F]{3,80}?) Investment focus'),
                  ("repl",r'Replication ([A-Za-z ]+?(?:\([^)]*\))?) Legal'),("dist",r'Distribution policy (\w+)'),
                  ("inception",r'Inception/ Listing Date (\d+ \w+ \d{4})')]:
        m = re.search(pat,s); out[k]=m.group(1) if m else None
    m = re.search(r'Stock exchange Listings(.*?)Further information',s)
    out["listings"]=m.group(1)[:900] if m else None
    return out
if __name__=="__main__":
    for i in sys.argv[1:]:
        o=get(i)
        print(i); [print("  ",k,":",v) for k,v in o.items() if k!="isin"]
