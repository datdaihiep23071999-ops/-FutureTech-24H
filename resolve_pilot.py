import concurrent.futures,json,pathlib,re,subprocess,sys,requests
p=pathlib.Path(sys.argv[1]); d=json.loads(p.read_text())
clips=[v for c in [d['intro'],*d['stories'],d['outro']] for v in c['visuals']]
def resolve(v):
    n=int(v['id'].split('-')[-1])
    page=requests.get(v['source_page'],headers={'User-Agent':'Mozilla/5.0'},timeout=50);page.raise_for_status()
    m=re.search(r'https://api.prd.commavservices.eu/thumbnail/I-'+str(n)+r'/([a-f0-9-]{36})/',page.text)
    if not m: raise RuntimeError('Unable to resolve '+v['id'])
    url=f'https://vod.prd.commavservices.eu/{n%20:02d}/{n}/{m.group(1)}/1080p-qaa.mp4?filename=I-{n}_16-9_INT_FHD-VIDEO.mp4'
    meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-rw_timeout','30000000','-show_entries','format=duration:stream=width,height','-of','json',url],timeout=75))
    duration=float(meta['format']['duration'])
    if not any(s.get('width',0)>=1920 and s.get('height',0)>=1080 for s in meta['streams']): raise RuntimeError('Not native Full HD '+v['id'])
    v['seconds']=min(v['seconds'],duration-float(v['start'])-0.1)
    if v['seconds']<5: raise RuntimeError('Insufficient source '+v['id'])
    v['url']=url
    print('TECHNICALLY_PROBED_RIGHTS_PENDING',v['id'],duration,flush=True)
    return v
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool: list(pool.map(resolve,clips))
p.write_text(json.dumps(d,indent=2))
