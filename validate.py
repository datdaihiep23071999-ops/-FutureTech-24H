import json, datetime as dt, pathlib, re, collections, sys
ROOT=pathlib.Path(__file__).resolve().parent
CFG=json.loads((ROOT/'config/channel.json').read_text())
UTC=dt.timezone.utc
def check(condition,msg):
    if not condition: raise ValueError(msg)
def stamp(s):
    d=dt.datetime.fromisoformat(s.replace('Z','+00:00')); check(d.tzinfo is not None,'Timestamp needs offset'); return d
def https(s): return isinstance(s,str) and s.startswith('https://')
def validate(d,history=()):
    check(d.get('status') in ('EDITOR_REVIEWED_PRIVATE_RENDER','PRIVATE_PILOT_RIGHTS_REVIEW_PENDING'),'Editorial review required')
    cutoff=stamp(d['cutoff']); check(cutoff<=dt.datetime.now(UTC)+dt.timedelta(minutes=5),'Future cutoff')
    check(re.fullmatch(r'\d{4}-\d{2}-\d{2}',d['edition']) is not None,'Edition YYYY-MM-DD')
    stories=d['stories']; check(8<=len(stories)<=12,'8–12 stories required')
    cats=collections.Counter(s['category'] for s in stories)
    check(set(cats)==set(CFG['categories']),'Invalid category')
    for c,(lo,hi) in CFG['categories'].items(): check(lo<=cats[c]<=hi,f'{c} count out of range')
    keys=set(history); seen_urls=set(); clip_ids=set(); clip_urls=set()
    for s in stories:
        for k in ('title','event_id','narration','impact','event_stage','event_at','published_at','source_urls','visuals'): check(bool(s.get(k)),f'Missing {k}')
        check(s['event_id'] not in keys,'Repeated event ID'); keys.add(s['event_id'])
        check(s['event_stage'] in ('announced','demo','prototype','trial','research','released','deployed','policy','planned'),'Unknown technology stage')
        event=stamp(s['event_at']); pub=stamp(s['published_at']); age=(cutoff-max(event,pub)).total_seconds()/3600
        check(event<=cutoff and pub<=cutoff,'Future event or publication'); check(0<=age<=72,'Outside 72-hour reporting window')
        if age>24 or (cutoff-event).total_seconds()>86400: check(bool(s.get('freshness_note')),'Older event requires clear freshness note')
        if s['category']=='showcase': check(s.get('showcase_type') in ('exhibition','conference','launch','prototype_demo','startup_announcement'),'Label actual showcase type')
        urls=s['source_urls']; check(isinstance(urls,list) and len(set(urls))>=2 and all(https(u) for u in urls),'Two independent source URLs required; manually verify independence')
        check(not (set(urls)&seen_urls),'Repeated news URL'); seen_urls.update(urls)
        check(s['impact'].strip().lower() not in s['title'].strip().lower(),'Explain impact independently')
        check(len(s['narration'].split())>=65,'Narration too short')
    for chapter in [d['intro'],*stories,d['outro']]:
        check(bool(chapter.get('narration')) and bool(chapter.get('visuals')),'Missing chapter narration or visuals')
        for v in chapter['visuals']:
            for k in ('id','url','source_page','license_url','credit','filmed_at','scope','rights_status','seconds','kind'): check(bool(v.get(k)),f'Missing visual {k}')
            check(v['id'] not in clip_ids and v['url'] not in clip_urls,'Duplicate source clip'); clip_ids.add(v['id']); clip_urls.add(v['url'])
            check(all(https(v[k]) for k in ('url','source_page','license_url')),'HTTPS source/license required')
            check(v['kind']=='real_video','Only genuine filmed video accepted')
            check((v['rights_status']=='EDITOR_CHECKED_LICENSE' or (d['status']=='PRIVATE_PILOT_RIGHTS_REVIEW_PENDING' and v['rights_status']=='REVIEW_REQUIRED_BEFORE_PUBLICATION' and v['source_page'].startswith('https://audiovisual.ec.europa.eu/en/media/video/'))) and v['scope'] in ('event','context'),'Rights or scope not verified')
            check(stamp(v['filmed_at'])<=cutoff,'Future footage'); check(float(v['seconds'])>0 and float(v.get('start',0))>=0,'Invalid clip timing')
    check(len(d.get('thumbnail_headlines',[]))==3,'Three thumbnail headlines required')
    check(all(0<len(x)<=55 for x in d['thumbnail_headlines']),'Thumbnail headline length')
    check(0<len(d.get('youtube_title',''))<=100 and bool(d.get('youtube_description')),'Missing YouTube metadata')
    return d
def load(path):
    d=json.loads(pathlib.Path(path).read_text(encoding='utf-8')); cutoff=stamp(d['cutoff']); seen=[]
    for f in (ROOT/'episodes').glob('*.json'):
        if f.resolve()==pathlib.Path(path).resolve(): continue
        prior=json.loads(f.read_text(encoding='utf-8'))
        if prior.get('status')!='EDITOR_REVIEWED_PRIVATE_RENDER': continue
        age=(cutoff-stamp(prior['cutoff'])).total_seconds()/86400
        if 0<=age<=30: seen.extend(s['event_id'] for s in prior['stories'])
    return validate(d,seen)
if __name__=='__main__': load(sys.argv[1]); print('Editorial schema checks passed; human review still required')
