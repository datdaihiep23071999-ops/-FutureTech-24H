"""Stationary logo, instantaneous changes among four safe corners."""
import random
INTERVAL=20
CORNERS=('top_left','top_right','bottom_left','bottom_right')
def corner_schedule(seed, groups=8):
    rng=random.Random(str(seed))
    result=[]
    for _ in range(groups):
        order=list(CORNERS)
        rng.shuffle(order)
        if result and order[0]==result[-1]:
            order[0],order[1]=order[1],order[0]
        result.extend(order)
    return result
def corner_overlay(seed):
    order=corner_schedule(seed)
    slot=f'mod(floor(t/{INTERVAL}),{len(order)})'
    right='+'.join(f'eq({slot},{i})' for i,c in enumerate(order) if c.endswith('right'))
    bottom='+'.join(f'eq({slot},{i})' for i,c in enumerate(order) if c.startswith('bottom'))
    # Leave the entire bottom subtitle strip clear. No interpolation or travel.
    x=f'36+(W-w-72)*({right})'
    y=f'28+(H-h-180)*({bottom})'
    return f"overlay=x='{x}':y='{y}':eval=frame"
