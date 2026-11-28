"""Shared render dimensions and Pillow canvas primitives."""

import functools
import math
import os

from PIL import Image, ImageDraw, ImageFont

W,H,FPS,SR=1080,1920,30,24000
C={'bg':'#F4F6F9','ink':'#14243B','muted':'#52677E','line':'#D5DDE8','white':'#FFFFFF','blue':'#245BE6','green':'#087D65','amber':'#A85B08','red':'#B33342','pale':'#EAF0FA','mint':'#E0F3EC','sand':'#FFF0D7','rose':'#FCE9E9'}
@functools.lru_cache(maxsize=60)
def font(n,b=False):
    choices=[os.getenv('REEL_FONT_BOLD' if b else 'REEL_FONT_REGULAR',''), '/usr/share/fonts/truetype/lato/Lato-'+('Bold' if b else 'Regular')+'.ttf','/System/Library/Fonts/Supplemental/Arial'+(' Bold' if b else '')+'.ttf','DejaVuSans'+('-Bold' if b else '')+'.ttf']
    for path in choices:
        if path:
            try: return ImageFont.truetype(path,round(n*1.5))
            except OSError: pass
    return ImageFont.load_default(size=round(n*1.5))

def pt(n): return round(n*1.5)
class Canvas:
    def __init__(self,im=None): self.im=im if im is not None else Image.new('RGB',(W,H),C['bg']); self.d=ImageDraw.Draw(self.im)
    def rect(self,x,y,w,h,fill,outline=None,r=14): self.d.rounded_rectangle(tuple(map(pt,(x,y,x+w,y+h))),radius=pt(r),fill=C.get(fill,fill),outline=C.get(outline,outline),width=pt(1.2))
    def line(self,pts,color='line',width=2): self.d.line([(pt(x),pt(y)) for x,y in pts],fill=C.get(color,color),width=pt(width),joint='curve')
    def circle(self,x,y,r,fill): self.d.ellipse(tuple(map(pt,(x-r,y-r,x+r,y+r))),fill=C.get(fill,fill))
    def text(self,s,x,y,size=24,color='ink',bold=False,maxw=560,center=False):
        f=font(size,bold); rows=[]
        for para in s.split('\n'):
            row=''
            for word in para.split():
                nxt=(row+' '+word).strip()
                if row and self.d.textlength(nxt,font=f)>pt(maxw): rows.append(row); row=word
                else: row=nxt
            rows.append(row)
        for j,row in enumerate(rows):
            if self.d.textlength(row,font=f)>pt(maxw): raise ValueError('Text overflow: '+row)
            self.d.text((pt(x),pt(y+j*size*1.22)),row,font=f,fill=C.get(color,color),anchor='mt' if center else 'lt')
        return len(rows)*size*1.22
    def pill(self,s,x,y,w,fg='blue',bg='pale'):
        self.rect(x,y,w,34,bg,r=9); self.text(s,x+w/2,y+7,17,fg,True,w-10,True)
    def arrow(self,x,y,xx,yy,color='blue'):
        self.line([(x,y),(xx,yy)],color,3); a=math.atan2(yy-y,xx-x); self.line([(xx-12*math.cos(a-.55),yy-12*math.sin(a-.55)),(xx,yy),(xx-12*math.cos(a+.55),yy-12*math.sin(a+.55))],color,3)
