"""Collect leads only; RSS is neither verification nor a license."""
import json, calendar, datetime as dt, pathlib, concurrent.futures
import feedparser, requests
ROOT=pathlib.Path(__file__).resolve().parent
UTC=dt.timezone.utc
def fetch(category,url):
    try:
        r=requests.get(url,timeout=25,headers={'User-Agent':'FutureTech24H/1.0'}); r.raise_for_status()
        feed=feedparser.parse(r.content); rows=[]
        for e in feed.entries:
            stamp=e.get('published_parsed') or e.get('updated_parsed')
            if not stamp: continue
            when=dt.datetime.fromtimestamp(calendar.timegm(stamp),UTC)
            age=(dt.datetime.now(UTC)-when).total_seconds()/3600
            if not 0<=age<=72: continue
            rows.append(dict(category=category,title=e.get('title',''),url=e.get('link',''),published_at=when.isoformat(),feed=url,age_hours=round(age,1),status='UNVERIFIED_LEAD'))
        return rows,None
    except Exception as e: return [],f'{url}: {e}'
def main():
    sources=json.loads((ROOT/'config/sources.json').read_text())['rss']; jobs=[(k,u) for k,urls in sources.items() for u in urls]
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as p: results=list(p.map(lambda a:fetch(*a),jobs))
    seen=set(); leads=[]; errors=[]
    for rows,error in results:
        if error: errors.append(error)
        for row in rows:
            key=row['title'].casefold().strip()
            if row['url'] and key not in seen: seen.add(key); leads.append(row)
    out=ROOT/'output'; out.mkdir(exist_ok=True)
    (out/'candidates.json').write_text(json.dumps({'status':'UNVERIFIED_LEADS_ONLY','collected_at':dt.datetime.now(UTC).isoformat(),'leads':sorted(leads,key=lambda r:r['age_hours']),'errors':errors},indent=2),encoding='utf-8')
    print(f'{len(leads)} leads, {len(errors)} source errors; editorial review required')
    if not leads: raise SystemExit('No recent leads available')
if __name__=='__main__': main()
