"""Select non-repeating, visibly changing footage ranges before expensive encoding.
Motion sampling is a screening proxy, not evidence of authenticity or license clearance.
"""
import math
import numpy as np
SAMPLE_FPS=2
SIZE=96*54
def sample_metrics(frames):
    frames=np.asarray(frames,dtype=np.float32).reshape(-1,SIZE)
    bright=frames.mean(axis=1)>4
    delta=np.abs(np.diff(frames,axis=0)).mean(axis=1)
    return bright,delta
def choose_ranges(frames, seconds, preferred=0, fps=SAMPLE_FPS):
    bright,delta=sample_metrics(frames)
    n=len(bright); target=math.ceil(seconds*fps)+1
    if n<target: raise ValueError('Not enough sampled footage')
    def score(a,b):
        light=float(bright[a:b].mean())
        dd=delta[a:b-1]
        moving=float((dd>.15).mean()) if len(dd) else 0
        median=float(np.median(dd)) if len(dd) else 0
        return light,moving,median
    def good(s):return s[0]>=.98 and s[1]>=.75 and s[2]>.15
    # Prefer one continuous excerpt; search beyond opening slates or static graphics.
    choices=[]
    for a in range(max(0,n-target+1)):
        s=score(a,a+target)
        if good(s): choices.append((s[1],s[0],s[2],-abs(a/fps-preferred),a,s))
    if choices:
        *_,a,s=max(choices)
        return [{'start':a/fps,'seconds':seconds,'brightness_fraction':s[0],'moving_sample_fraction':s[1],'median_delta':s[2]}]
    # If a source contains intermittent slates, use chronological, disjoint
    # excerpts from that same chapter's unique source, never repeat a frame.
    # Fixed blocks of 6s, then 3s, allow removal of quiet portions.
    blocks=[]; remaining=seconds; used=[]
    for step_seconds in (6,3):
        step=step_seconds*fps
        candidates=[]
        for a in range(0,n-step-1,step):
            b=a+step+1
            if any(a<y and b>x for x,y in used):continue
            s=score(a,b)
            if good(s):candidates.append((s[1],s[2],a,b,s))
        for _,__,a,b,s in sorted(candidates,reverse=True):
            if remaining<=1e-6:break
            if any(a<y and b>x for x,y in used):continue
            length=min(step_seconds,remaining)
            # Recheck the shorter final excerpt, not merely its enclosing block.
            end=a+math.ceil(length*fps)+1
            short=score(a,end)
            if not good(short):continue
            blocks.append({'start':a/fps,'seconds':length,'brightness_fraction':short[0],'moving_sample_fraction':short[1],'median_delta':short[2]})
            used.append((a,end));remaining-=length
        if remaining<=1e-6:break
    if remaining>1e-6:raise ValueError(f'Insufficient non-repeating moving footage: missing {remaining:.2f}s; manual review or different source required')
    return sorted(blocks,key=lambda x:x['start'])
