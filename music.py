"""Original synthesized underscore for Tomorrow24H, no samples or existing songs."""
import numpy as np
def bed(n,rate=24000):
    # Soft synth pad and restrained plucks, original four-chord voicings.
    x=np.zeros(n,dtype=np.float32); step=4*rate
    chords=[(110,164.81,220,261.63),(130.81,196,261.63,329.63),(98,146.83,196,246.94),(82.41,123.47,164.81,220)]
    for k,start in enumerate(range(0,n,step)):
        m=min(step,n-start); t=np.arange(m,dtype=np.float64)/rate
        env=np.minimum(1,t/.35)*np.minimum(1,(4-t)/.5)
        z=np.zeros(m)
        for i,f in enumerate(chords[k%4]):
            z+=(np.sin(2*np.pi*f*t+i*.4)+.12*np.sin(2*np.pi*(f+0.6)*t))*.09
        for j in range(8):
            q=t-j*.5; u=np.maximum(q,0); f=chords[k%4][j%4]*2
            z+=.075*(q>=0)*(1-np.exp(-u*60))*np.exp(-u*7)*np.sin(2*np.pi*f*u)
        x[start:start+m]=(z*env).astype(np.float32)
    fade=min(rate,n//2)
    if fade: x[:fade]*=np.linspace(0,1,fade);x[-fade:]*=np.linspace(1,0,fade)
    return x
def mix(voice,rate=24000,ratio=.4):
    voice=np.asarray(voice,dtype=np.float32); music=bed(len(voice),rate)
    active=np.abs(voice)>.01
    rms=lambda x: float(np.sqrt(np.mean(x.astype(np.float64)**2)))
    vr=rms(voice[active]) if np.any(active) else 0
    mr=rms(music[active]) if np.any(active) else rms(music)
    music*=ratio*vr/max(mr,1e-8)
    mixed=voice+music; gain=min(1,.96/max(float(np.max(np.abs(mixed))),1e-8))
    return (mixed*gain).astype(np.float32),music.astype(np.float32)
