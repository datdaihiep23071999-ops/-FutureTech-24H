"""Reviewed edition -> Full HD MP4, actual TTS chunk timing, draft review assets."""
import argparse, json, pathlib, re, subprocess, math, shutil
import numpy as np
import soundfile as sf
import requests
from PIL import Image, ImageDraw, ImageFont
from validate import ROOT, CFG, load, check
from music import mix
from motion import choose_ranges, sample_metrics, SAMPLE_FPS
WORK=ROOT/'.work'; OUT=ROOT/'output'; MODELS=ROOT/'models'
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
RATE=24000; FPS=30
BASE='https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/'
def run(*args): subprocess.run([str(a) for a in args],check=True)
def ff(*args): run('ffmpeg','-hide_banner','-loglevel','error','-y',*args)
def probe(p): return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(p)]))
def duration(p): return float(probe(p)['format']['duration'])
def fetch(url,p,minimum=1024):
    if p.exists() and p.stat().st_size>=minimum: return
    temp=p.with_suffix(p.suffix+'.part')
    with requests.get(url,stream=True,timeout=(30,90),headers={'User-Agent':'Tomorrow24H/1.0'}) as r:
        r.raise_for_status()
        with temp.open('wb') as f:
            for b in r.iter_content(1024*1024): f.write(b)
    check(temp.stat().st_size>=minimum,f'Incomplete file {url}'); temp.replace(p)
def setup_tts():
    from kokoro_onnx import Kokoro
    MODELS.mkdir(exist_ok=True)
    for file in ('kokoro-v1.0.onnx','voices-v1.0.bin'): fetch(BASE+file,MODELS/file,20_000_000)
    return Kokoro(str(MODELS/'kokoro-v1.0.onnx'),str(MODELS/'voices-v1.0.bin'))
def chunks(text):
    for sent in re.split(r'(?<=[.!?])\s+',text.strip()):
        buf=[]
        for word in sent.split():
            if buf and len(' '.join(buf+[word]))>84:
                yield ' '.join(buf); buf=[]
            buf.append(word)
        if buf: yield ' '.join(buf)
def ts(n):
    ms=round(n*1000); return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
def synth(tts,text,path):
    samples=[]; cues=[]; pos=0
    for line in chunks(text):
        a,sr=tts.create(line,voice=CFG['voice'],speed=CFG['speed'],lang='en-us'); check(sr==RATE,'Unexpected sample rate')
        a=np.asarray(a,dtype=np.float32).reshape(-1); check(len(a)>0 and np.isfinite(a).all(),'Bad TTS audio')
        cues.append((pos/RATE,(pos+len(a))/RATE,line)); samples.extend([a,np.zeros(1920,dtype=np.float32)]); pos+=len(a)+1920
    check(bool(samples),'No narration'); audio=np.concatenate(samples)
    check(np.max(np.abs(audio))>0.001,'Silent narration')
    frames=math.ceil(len(audio)*FPS/RATE); total=frames*RATE//FPS
    audio=np.pad(audio,(0,total-len(audio))); sf.write(path,np.clip(audio,-.98,.98),RATE)
    return frames/FPS,cues
def srt(cues,path):
    path.write_text(''.join(f'{i}\n{ts(a)} --> {ts(b)}\n{line}\n\n' for i,(a,b,line) in enumerate(cues,1)),encoding='utf-8')
def wordmark():
    # User-supplied Tomorrow24H round logo; mask only the exterior corners.
    logo=WORK/'logo.png'
    source=ROOT/'assets/Tomorrow24H_logo.webp'
    check(source.is_file(),'Missing official Tomorrow24H logo')
    im=Image.open(source).convert('RGBA').resize((120,120),Image.Resampling.LANCZOS)
    mask=Image.new('L',(480,480),0)
    ImageDraw.Draw(mask).ellipse((1,1,478,478),fill=255)
    im.putalpha(mask.resize((120,120),Image.Resampling.LANCZOS))
    im.save(logo); return logo
def moving_overlay():
    # One clockwise lap every 80s, safe margins and clearance for subtitles.
    p='mod(t,80)'
    x=f"36+(W-w-72)*(clip({p}/20,0,1)-clip(({p}-40)/20,0,1))"
    y=f"28+(H-h-180)*(clip(({p}-20)/20,0,1)-clip(({p}-60)/20,0,1))"
    return f"overlay=x='{x}':y='{y}':eval=frame"
def thumbnail(d):
    im=Image.new('RGB',(1280,720),'#071426'); draw=ImageDraw.Draw(im)
    draw.rectangle((0,0,1280,115),fill='#102a48'); draw.text((42,25),'Tomorrow24H',font=ImageFont.truetype(FONT,54),fill='#00d7ff')
    draw.text((910,42),d['edition'],font=ImageFont.truetype(FONT,28),fill='white')
    for i,headline in enumerate(d['thumbnail_headlines']):
        y=140+i*185; draw.rounded_rectangle((36,y,1244,y+165),radius=18,fill=['#133752','#302857','#104a47'][i]); draw.text((65,y+35),str(i+1),font=ImageFont.truetype(FONT,64),fill='#00d7ff')
        size=46
        while size>20 and draw.textlength(headline,font=ImageFont.truetype(FONT,size))>1080: size-=2
        draw.text((158,y+53),headline,font=ImageFont.truetype(FONT,size),fill='white')
    im.save(OUT/'thumbnail.jpg',quality=94)
def footage_segment(v,index,seconds):
    print('FOOTAGE_START',v['id'],'requested_seconds',seconds,flush=True)
    raw=WORK/f'raw-{index:03}.mp4'; fetch(v['url'],raw,10000); p=probe(raw)
    vs=next((s for s in p['streams'] if s['codec_type']=='video'),None); check(vs is not None,'No video stream '+v['id'])
    check(vs['width']>=1920 and vs['height']>=1080,'Footage not native Full HD '+v['id'])
    source_duration=float(p['format']['duration'])
    check(source_duration>=seconds+.5,'Source too short; no looping allowed '+v['id'])
    # Sample the unbranded original first. Do not let logo or captions count as motion.
    sampled=subprocess.check_output(['ffmpeg','-v','error','-threads','2','-i',str(raw),'-an','-vf',f'fps={SAMPLE_FPS},scale=96:54:flags=fast_bilinear,format=gray','-f','rawvideo','-'],timeout=600)
    frames=np.frombuffer(sampled,dtype=np.uint8).reshape(-1,96*54)
    try: ranges=choose_ranges(frames,seconds,float(v.get('start',0)))
    except ValueError as e: raise ValueError(f'{v["id"]}: {e}') from e
    print('FOOTAGE_SELECTED',v['id'],json.dumps(ranges),flush=True)
    filt='scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=30,setsar=1'
    pieces=[]; remaining=round(seconds*FPS)
    for j,r in enumerate(ranges):
        count=remaining if j==len(ranges)-1 else round(r['seconds']*FPS)
        check(count>0,'Invalid selected duration '+v['id'])
        path=WORK/f'clip-{index:03}-{j:03}.mp4'
        ff('-ss',r['start'],'-i',raw,'-an','-vf',filt,'-frames:v',count,'-c:v','libx264','-preset','veryfast','-crf','21','-pix_fmt','yuv420p',path)
        check(abs(duration(path)-count/FPS)<.08,'Clip duration mismatch '+v['id'])
        pieces.append(path);remaining-=count
    check(remaining==0,'Selected frame count mismatch '+v['id'])
    out=WORK/f'clip-{index:03}.mp4'
    if len(pieces)==1: pieces[0].replace(out)
    else: concat(pieces,out)
    check(abs(duration(out)-seconds)<.08,'Combined clip duration mismatch '+v['id'])
    # Check the encoded result as well, using multiple short-interval samples.
    sampled=subprocess.check_output(['ffmpeg','-v','error','-i',str(out),'-an','-vf',f'fps={SAMPLE_FPS},scale=96:54:flags=fast_bilinear,format=gray','-f','rawvideo','-'],timeout=300)
    bright,delta=sample_metrics(np.frombuffer(sampled,dtype=np.uint8))
    moving=float((delta>.15).mean()); light=float(bright.mean())
    check(light>=.95 and moving>=.70 and float(np.median(delta))>.15,f'Encoded motion screening failed {v["id"]}: light={light:.3f}, moving={moving:.3f}')
    v['selected_ranges']=ranges;v['encoded_motion_sample_fraction']=moving;v['encoded_brightness_fraction']=light
    print('FOOTAGE_PASS',v['id'],f'motion={moving:.3f}',flush=True)
    return out
def concat(paths,out):
    p=out.with_suffix('.concat'); p.write_text(''.join(f"file '{x.resolve()}'\n" for x in paths)); ff('-f','concat','-safe','0','-i',p,'-c','copy',out)
def render(d,tts):
    logo=wordmark(); chapters=[d['intro'],*d['stories'],d['outro']]; clips=[]; cues=[]; offset=0; audios=[]; used=[]
    for i,c in enumerate(chapters):
        wav=WORK/f'voice-{i:02}.wav'; sec,local=synth(tts,c['narration'],wav); audios.append(sf.read(wav,dtype='float32')[0]); cues.extend((a+offset,b+offset,t) for a,b,t in local); offset+=sec; c['_seconds']=sec
    print('NARRATION_TOTAL_SECONDS',offset,flush=True)
    check(CFG['min_duration']<=offset<=CFG['max_duration'],f'Runtime {offset:.1f}s outside 8–10 minutes; revise script')
    for i,c in enumerate(chapters):
        remaining=round(c['_seconds']*FPS); segment_paths=[]
        for v in c['visuals']:
            frames=min(remaining,math.floor(float(v['seconds'])*FPS))
            if frames<=0: break
            if frames<3: raise ValueError('Too short final clip; adjust plan')
            seg=footage_segment(v,len(used),frames/FPS); segment_paths.append(seg); used.append({**v,'used_seconds':frames/FPS,'chapter':i}); remaining-=frames
        check(remaining==0,'Not enough distinct moving footage for narration; add licensed clips')
        joined=WORK/f'chapter-{i:02}.mp4'; concat(segment_paths,joined); clips.append(joined)
    silent=WORK/'silent.mp4'; concat(clips,silent); sub=OUT/'English_Subtitles.srt'; srt(cues,sub)
    audio=WORK/'voice.wav'; voice=np.concatenate(audios); sf.write(audio,np.clip(voice,-.98,.98),RATE)
    vf=f"[0:v][1:v]{moving_overlay()},subtitles='{sub}':force_style='FontName=DejaVu Sans,FontSize=22,PrimaryColour=&H00FFFFFF,OutlineColour=&H00001020,BorderStyle=1,Outline=2,Shadow=0,Alignment=2,MarginV=32'[v]"
    args=['-i',silent,'-i',logo,'-i',audio]; maps=['-map','[v]','-map','2:a:0']; license_info=None
    if d.get('enable_music',CFG.get('music_enabled',True)):
        mixed,bed=mix(voice,RATE,CFG['music_gain'])
        sf.write(audio,mixed,RATE); sf.write(OUT/'Original_Tomorrow24H_Music.wav',bed,RATE)
        license_info={'title':'Tomorrow24H original electronic underscore','source':'music.py - synthesized from original note pattern; no external samples','voice_relative_rms':CFG['music_gain'],'rights_status':'ORIGINAL_GENERATED_NO_EXTERNAL_RECORDINGS'}
    final=OUT/f'Tomorrow24H_{d["edition"]}_FullHD.mp4'
    ff(*args,'-filter_complex',vf,*maps,'-c:v','libx264','-preset','veryfast','-crf','21','-pix_fmt','yuv420p','-r',30,'-c:a','aac','-b:a','192k','-t',offset,'-movflags','+faststart',final)
    p=probe(final); vs=next(s for s in p['streams'] if s['codec_type']=='video'); check(vs['width']==1920 and vs['height']==1080 and vs['r_frame_rate']=='30/1' and vs['codec_name']=='h264','Final video QC failed'); check(abs(float(p['format']['duration'])-offset)<.25 and sum(s['codec_type']=='audio' for s in p['streams'])==1,'Final duration/audio QC failed')
    ff('-i',final,'-f','null','-')
    thumbnail(d); (OUT/'Publish.txt').write_text(d['youtube_title']+'\n\n'+d['youtube_description']+'\n\nSources:\n'+'\n'.join(s['title']+'\n'+'\n'.join(s['source_urls']) for s in d['stories']),encoding='utf-8')
    (OUT/'Sources_and_Rights.json').write_text(json.dumps({'status':'PRIVATE_REVIEW_ONLY','public_release_approved':False,'technical_checks_passed':True,'human_accuracy_and_rights_review_required':True,'motion_sample_is_not_proof_of_authenticity':True,'duration_seconds':offset,'planned_real_video_fraction':1.0,'logo':'user-supplied round badge, 120px, clockwise 80-second perimeter cycle','context_disclosure':'Spoken opening and subtitles plus source manifest and description; no persistent upper-left label','rights_review_pending':d['status']=='PRIVATE_PILOT_RIGHTS_REVIEW_PENDING','edition':d['edition'],'stories':d['stories'],'used_footage':used,'music':license_info},indent=2),encoding='utf-8')
def smoke(tts):
    sec,cues=synth(tts,'Welcome to Tomorrow twenty four H. From artificial intelligence to emerging technology, we explore the innovations shaping tomorrow. This is a voice test, not a news report.',OUT/'smoke.wav'); srt(cues,OUT/'smoke.srt')
    voice=sf.read(OUT/'smoke.wav',dtype='float32')[0]; mixed,bed=mix(voice,RATE,CFG['music_gain']); sf.write(OUT/'smoke.wav',mixed,RATE)
    logo=wordmark(); sub=OUT/'smoke.srt'
    filt=f"[0:v][1:v]{moving_overlay()},subtitles='{sub}'[v]"
    ff('-f','lavfi','-i','testsrc2=size=1920x1080:rate=30','-i',logo,'-i',OUT/'smoke.wav','-filter_complex',filt,'-map','[v]','-map','2:a:0','-t',sec,'-c:v','libx264','-preset','ultrafast','-pix_fmt','yuv420p','-c:a','aac',OUT/'smoke_NOT_FOR_PUBLICATION.mp4')
    p=probe(OUT/'smoke_NOT_FOR_PUBLICATION.mp4'); v=next(s for s in p['streams'] if s['codec_type']=='video')
    check(v['width']==1920 and v['height']==1080 and v['r_frame_rate']=='30/1' and abs(float(p['format']['duration'])-sec)<.25,'Smoke QC failed')
    print('KOKORO_FULLHD_SMOKE_PASSED',CFG['voice'],sec,flush=True)
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('episode',nargs='?'); ap.add_argument('--smoke',action='store_true'); a=ap.parse_args()
    check(a.smoke or a.episode,'Specify reviewed episode or --smoke'); d=None if a.smoke else load(a.episode)
    for p in (WORK,OUT):
        if p.exists(): shutil.rmtree(p)
        p.mkdir()
    tts=setup_tts(); smoke(tts) if a.smoke else render(d,tts)
if __name__=='__main__': main()
