"""Resolve each official EU archive candidate, retaining rights and source provenance."""
import concurrent.futures, json, pathlib, re, subprocess, sys, time, requests
p=pathlib.Path(sys.argv[1]); d=json.loads(p.read_text())
clips=[v for c in [d['intro'],*d['stories'],d['outro']] for v in c['visuals']]
all_ids=[c['id'] for v in clips for c in [v,*v.get('fallbacks',[])]]
if len(set(all_ids))!=len(all_ids): raise ValueError('Footage candidates must be unique across chapters')
def probe(v):
    n=int(v['id'].split('-')[-1])
    urls=[]; errors=[]
    if v.get('url','').startswith('https://vod.prd.commavservices.eu/'): urls.append(v['url'])
    headers={'User-Agent':'Mozilla/5.0','Accept':'text/html,application/xhtml+xml,*/*'}
    for host in ('audiovisual.ec.europa.eu',):
        for lang in ('en','de','fr'):
            if urls: break
            page=f'https://{host}/{lang}/media/video/I-{n}'
            try:
                r=requests.get(page,headers=headers,timeout=35); r.raise_for_status()
                html=r.text.replace(r'\/','/').replace(r'\u002F','/').replace(r'\u002f','/')
                direct=re.findall(r'https://vod\.prd\.commavservices\.eu/[^"\'\s<>]+?1080p[^"\'\s<>]*?\.mp4',html)
                urls.extend(dict.fromkeys(u for u in direct if f'/{n}/' in u))
                m=re.search(r'https://api\.prd\.commavservices\.eu/thumbnail/I-'+str(n)+r'/([a-f0-9-]{36})/',html,re.I)
                if m:
                    urls.append(f'https://vod.prd.commavservices.eu/{n%20:02d}/{n}/{m.group(1)}/1080p-qaa.mp4?filename=I-{n}_16-9_INT_FHD-VIDEO.mp4')
            except (requests.RequestException,ValueError) as e: errors.append(str(e))
    if not urls: raise RuntimeError('No official MP4 link for '+v['id']+' '+ '; '.join(errors))
    for url in dict.fromkeys(urls):
        try:
            meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-rw_timeout','30000000','-show_entries','format=duration:stream=width,height','-of','json',url],timeout=75))
            duration=float(meta['format']['duration'])
            if not any(s.get('width',0)>=1920 and s.get('height',0)>=1080 for s in meta['streams']): raise RuntimeError('Not native Full HD')
            available=duration-float(v['start'])-0.1
            if available<min(75,float(v['seconds'])): raise RuntimeError('Insufficient duration '+str(available))
            result={k:val for k,val in v.items() if k!='fallbacks'}
            result['url']=url;result['seconds']=min(float(v['seconds']),available)
            result['probed_source_duration']=duration
            return result
        except Exception as e: errors.append(str(e))
    raise RuntimeError(v['id']+': '+'; '.join(errors))
def resolve(v):
    attempts=[]
    for candidate in [v,*v.get('fallbacks',[])]:
        for attempt in range(2):
            try:
                result=probe(candidate)
                result['resolver_attempts']=attempts
                if candidate['id']!=v['id']:result['fallback_for']=v['id']
                print('TECHNICALLY_PROBED_RIGHTS_PENDING',result['id'],result['probed_source_duration'],flush=True)
                return result,None
            except Exception as e:
                attempts.append({'id':candidate['id'],'attempt':attempt+1,'error':str(e)})
                print('SOURCE_ATTEMPT_FAILED',candidate['id'],attempt+1,str(e),flush=True)
                if attempt==0:time.sleep(2)
    return None,{'original':v['id'],'errors':attempts}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool: results=list(pool.map(resolve,clips))
failures=[err for _,err in results if err]
pathlib.Path('footage-preflight.json').write_text(json.dumps({'rights_review_pending':True,'resolved':[r for r,e in results if r],'failures':failures},indent=2))
if failures: raise RuntimeError('Unresolved footage candidates: '+json.dumps(failures))
for v,(result,_) in zip(clips,results):v.clear();v.update(result)
if len({v['url'] for v in clips})!=len(clips):raise RuntimeError('Duplicate resolved source URLs')
p.write_text(json.dumps(d,indent=2))
