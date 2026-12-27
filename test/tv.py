#!/usr/bin/env python3
"""What an old television makes of the picture: the composite signal of the NES, calculated and turned back into colours.

    python3 test/tv.py ROM SECTION[@FRAMES] .. OUT.png      above the digital picture, below the television

The levels and phases of the signal are those documented on the NESdev wiki ("NTSC video"). It is a calculation, no measurement: a real set adds its
own filters, tint and glow. It is good for one question: do finely mixed colours blend, and into what?
"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nes
from nes import Nes

LO=[0.350,0.518,0.962,1.550]; HI=[1.094,1.506,1.962,1.962]; BLACK,WHITE=0.518,1.962
def table():
    t=np.zeros((64,12))
    for c in range(64):
        h,l=c&15,c>>4
        if h>13: l=1
        lo,hi=LO[l],HI[l]
        if h==0: lo=hi
        if h>12: hi=lo
        for p in range(12): t[c,p]=(hi if (h+p+8)%12<6 else lo)
    return (t-BLACK)/(WHITE-BLACK)
T=table()
def decode(fb,frame=0,ywidth=12,cwidth=24):
    """fb: 240 x 256 colour numbers -> 240 x 256 x 3, one field"""
    H,W=fb.shape; out=np.zeros((H,W,3))
    for y in range(H):
        ph0=(y*4+frame*4)%12                       # 341 dots of 8 samples a line: the phase moves by 4 of 12
        n=np.arange(W*8); ph=(n+ph0)%12; s=T[np.repeat(fb[y],8),ph]
        pad=48; s=np.concatenate([np.zeros(pad),s,np.zeros(pad)]); a=(np.arange(-pad,W*8+pad)+ph0)*np.pi/6+TINT
        def box(v,w): c=np.cumsum(np.concatenate([[0],v])); return lambda m:(c[m+w//2]-c[m-w//2])/w
        m=np.arange(W)*8+4+pad
        Y=box(s,ywidth)(m); I=box(s*np.cos(a),cwidth)(m)*2; Q=box(s*np.sin(a),cwidth)(m)*2
        out[y,:,0]=Y+0.946882*I+0.623557*Q; out[y,:,1]=Y-0.274788*I-0.635691*Q; out[y,:,2]=Y-1.108545*I+1.709007*Q
    return out
TINT = 0.1308996938995747                      # so that plain areas get the colours of test/nes.py; see fit


def fit(palette):
    """turn the hue so that plain areas get the colours of the palette we use everywhere"""
    global TINT; best=None
    for k in range(48):
        TINT=k*np.pi/24; e=0
        for c in (0x11,0x16,0x1A,0x27,0x05,0x2C):
            r=decode(np.full((1,40),c))[0,20]; e+=((np.clip(r,0,1)*255-np.array(palette[c]))**2).sum()
        if best is None or e<best[0]: best=(e,TINT)
    TINT=best[1]; return best
def tv(fb):
    """what the eye sees: both fields together"""
    return np.clip((decode(fb,0)+decode(fb,1)+decode(fb,2))/3,0,1)


def scene(rom, sec, ahead):
    Nes.look = None
    g = Nes(rom)
    g.step(200)
    if sec:
        g.ram[0xA7] = 0x0F
    g.press("start", 6, 0)
    g.step(330 if sec else 0)
    for _ in range(sec):
        g.press("a", 6, 12)
    if sec:
        g.press("start", 6, 0)
    for _ in range(2500):
        g.step()
        if g.ram[0xCD] == 3 and g.ram[0x4F0] & 0x80:
            break
    for i in range(ahead):
        if 0xC39C <= g.pc < 0xC3A2:
            g.ram[0x4F0] |= 0x40
            g.ram[0x647] = 0
        g.hold("right" if i % 110 < 84 else "right+a")
        g.step()
    return (np.frombuffer(bytes(g.fb), np.uint8) & 63).reshape(240, 256)


if __name__ == "__main__":
    rom, *scenes, out = sys.argv[1:]
    sheet = Image.new("RGB", (len(scenes) * 776, 2 * 724), (60, 60, 60))
    colours = np.array([((v >> 16) & 255, (v >> 8) & 255, v & 255) for v in nes.PALETTE], np.uint8)
    for i, s in enumerate(scenes):
        sec, _, n = s.partition("@")
        fb = scene(rom, int(sec), int(n or 100))
        big = np.repeat(np.repeat((tv(fb) * 255).astype(np.uint8), 3, 0), 3, 1).astype(float)
        big[2::3] *= 0.72                        # the gaps between the lines
        sheet.paste(Image.fromarray(colours[fb]).resize((768, 720), 0), (i * 776, 0))
        sheet.paste(Image.fromarray(big.astype(np.uint8)), (i * 776, 724))
    sheet.save(out)
