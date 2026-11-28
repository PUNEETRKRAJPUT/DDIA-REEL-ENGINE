#!/usr/bin/env python3
"""Offline 1080p technical reel pilot. No network or API calls."""
import argparse, functools, json, math, os, shutil, subprocess, tempfile, wave
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from voice import DirectoryVoice, EspeakVoice, KokoroVoice, load_pronunciations

# Original example; the public repo contains no book text.
LESSON = [
    ('01 / THE BUG', 'You saved it.\nSo why is it gone?', ['You change your delivery address from Home to Office.', 'The update succeeds. But after refresh, Home is back.'], 'A successful write can be followed by a stale read.'),
    ('02 / THE WRITE', 'One write.\nTwo database nodes.', ['The API sends the change to the primary database.', 'The primary commits Office and returns success.'], 'The write is committed on the primary.'),
    ('03 / THE DELAY', 'The replica\nis behind.', ['With asynchronous replication, the replica can apply the update later.', 'Until then, the primary says Office and the replica still says Home.'], 'Acknowledgment does not mean every replica is current.'),
    ('04 / THE READ', 'Refresh reads\nold data.', ['The next request goes to the read replica.', 'It returns Home. The write was not lost. The read was stale.'], 'Read-your-writes is not guaranteed by async replication.'),
    ('05 / OPTION ONE', 'Read from\nthe primary.', ['For reads that must see your recent write, route them to the primary.', 'That gives freshness in this example, but adds primary load.'], 'Trade-off: freshness vs. read scaling.'),
    ('06 / OPTION TWO', 'Wait for\nthe replica.', ['Remember the write position. Read only when the replica has applied it.', 'Waiting adds latency. Set a timeout and fall back to a current node.'], 'Trade-off: freshness vs. latency.'),
    ('07 / YOUR TURN', 'Can you read\nit safely?', ['Your write is at version forty-two, but the replica is at forty-one. Can it confirm the new address?', 'No. Wait or use a current node. For a dashboard that tolerates lag, a replica may be fine.'], 'Read-your-writes is about your own updates.'),
]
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
    def db(self,x,y,label,value,tone):
        self.rect(x,y,244,180,'white','line',18); self.rect(x+15,y+16,44,44,'pale',r=10)
        for k in range(3): self.rect(x+23,y+24+10*k,28,6,'blue',r=2)
        self.text(label,x+68,y+24,22,'muted',True,162)
        self.text('ADDRESS',x+17,y+74,18,'muted',True,205)
        self.text(value,x+17,y+100,39,tone,True,205)
        self.text('v'+('42' if value=='Office' else '41'),x+17,y+152,19,'muted',True,205)
    def app(self,value,status,tone,y=389):
        self.rect(140,y,374,138,'white','line',18); self.text('ORDER SERVICE',163,y+16,20,'muted',True,330)
        self.text(value,163,y+47,34,'ink',True,330); self.pill(status,163,y+95,328,tone,{'green':'mint','red':'rose','amber':'sand','blue':'pale'}[tone])

# State assertions make the illustrative sequence explicit, not a simulated real database.
def states(i,j):
    if i==0: return ('Office','Home')
    if i==1: return ('Home' if j==0 else 'Office','Home')
    if i in (2,3,4): return ('Office','Home')
    return ('Office','Office' if i==6 or j==1 else 'Home')

def layout(i,j):
    label,title,phrases,point=LESSON[i]; c=Canvas(); c.rect(0,0,720,7,'blue',r=0)
    c.text('BEYOND / CRUD',48,108,22,'blue',True); c.text('DATA SYSTEMS   /   001',48,142,16,'muted',True)
    c.text(label,48,195,19,'blue',True); c.text(title,48,229,52,'ink',True,560)
    c.rect(40,366,574,466,'#E8EEF8',r=28)
    arrows=[]
    if i==0:
        c.rect(78,390,496,354,'white','line',22); c.text('EDIT DELIVERY ADDRESS',104,420,18,'muted',True)
        c.text('Address',104,475,18,'muted'); c.rect(104,511,444,74,'bg','line'); c.text('Office' if j==0 else 'Home',126,529,34,'ink',True)
        c.rect(104,609,444,72,'blue' if j==0 else 'rose'); c.text('Save successful' if j==0 else 'After refresh: old value',326,631,24,'white' if j==0 else 'red',True,418,True)
        c.text('Same order. Different value.',104,704,17,'muted',True)
    elif i==6:
        if j==0:
            c.rect(70,396,512,176,'white','line',18)
            c.text('YOUR WRITE',94,420,16,'muted',True)
            c.text('42',94,450,64,'green',True)
            c.text('REPLICA',342,420,16,'muted',True)
            c.text('41',342,450,64,'amber',True)
            c.rect(70,610,512,64,'pale',r=12); c.text('A.  Read the replica now',94,629,25,'blue',True,465)
            c.rect(70,692,512,64,'pale',r=12); c.text('B.  Wait or route elsewhere',94,711,25,'blue',True,465)
            c.text('Predict before the answer.',70,787,21,'muted',True,520)
        else:
            c.rect(70,396,512,118,'mint',r=18); c.text('B.  Wait or route elsewhere',94,422,28,'green',True,460); c.text('41 is older than your write at 42.',94,470,22,'ink',False,460)
            for k,(name,desc,tone,bg) in enumerate([('Address confirmation','Need the saved value','green','mint'),('Analytics dashboard','May tolerate stale data','blue','pale')]):
                y=538+k*140; c.rect(70,y,512,126,'white','line',18); c.pill('FRESHNESS' if k==0 else 'SCALING',92,y+12,136,tone,bg); c.text(name,92,y+48,26,'ink',True,465); c.text(desc,92,y+85,20,'muted',False,465)
    else:
        primary,replica=states(i,j)
        appval=('Change: Office' if i==1 and j==0 else 'Saved: Office' if i in (1,2) else 'Read address' if j==0 else ('Home' if i==3 else 'Office'))
        stat=('WRITE' if i==1 and j==0 else '200 OK' if i==1 else 'REPLICATION PENDING' if i==2 else 'GET /order' if j==0 else 'STALE RESPONSE' if i==3 else 'FRESH RESPONSE')
        tone='red' if i==3 and j==1 else 'amber' if i==2 else 'green' if j==1 else 'blue'
        c.app(appval,stat,tone)
        c.db(70,630,'PRIMARY',primary,'green' if primary=='Office' else 'muted'); c.db(338,630,'REPLICA',replica,'green' if replica=='Office' else 'amber')
        if i==1: arrows.append((234,518,190,628,'blue') if j==0 else (190,628,234,518,'green'))
        if i==2: c.pill('APPLY PENDING',245,575,164,'amber','sand'); arrows.append((192,808,448,808,'amber'))
        if i==3: arrows.append((420,518,460,628,'blue') if j==0 else (460,628,420,518,'red'))
        if i==4: arrows.append((234,518,190,628,'blue') if j==0 else (190,628,234,518,'green'))
        if i==5:
            c.pill('POSITION 42',253,575,148,'green' if j else 'amber','mint' if j else 'sand'); arrows.append((192,808,448,808,'green' if j else 'amber'))
            if j: arrows.append((460,628,420,518,'green'))
        for x,y,xx,yy,col in arrows: c.arrow(x,y,xx,yy,col)
    c.rect(48,850,558,112,'ink',r=14); c.text('ENGINEERING TAKEAWAY',70,862,17,'#A6C2FF',True,510); c.text(point,70,889,24 if len(point)>55 else 27,'white',True,510)
    c.rect(48,979,558,120,'white','line',15); c.text(phrases[j],327,992,23 if len(phrases[j])>100 else 26 if len(phrases[j])>70 else 29,'ink',True,518,True)
    c.text('ORIGINAL EXAMPLE  /  DRAFT',48,1124,16,'muted',True)
    return c.im,arrows

def frame(base,arrows,phase,progress,scene=None):
    c=Canvas(base.copy())
    # Delay the visible result until the event reaches its destination.
    if phase < .9 and scene in ((3,1),(4,1)):
        c.app('Read address','GET /order','blue')
    if scene == (5,1):
        if phase < .9: c.db(338,630,'REPLICA','Home','amber')
        if phase < 1.8: c.app('Read address','GET /order','blue')
        for x,y,xx,yy,col in arrows: c.arrow(x,y,xx,yy,col)
    c.rect(48,166,558,4,'line',r=2); c.rect(48,166,max(1,558*progress),4,'blue',r=2)
    for x,y,xx,yy,col in arrows:
        # Each scene depicts one event, not a continuous stream of retries.
        raw=(phase-(.9 if scene==(5,1) and y!=808 else 0))/.9
        if raw<0: continue
        t=min(1.0,max(0.0,raw)); t=t*t*(3-2*t)
        if col=='amber': t*=0.68  # pending transfer has not completed
        px=x+(xx-x)*t; py=y+(yy-y)*t
        c.circle(px,py,15,'white'); c.circle(px,py,11,col); c.circle(px,py,4,'white')
    return c.im

def run(args): subprocess.run(args,check=True,stdout=subprocess.DEVNULL)
def stamp(t):
    ms=round(t*1000); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); s,ms=divmod(ms,1000); return f'{h:02}:{m:02}:{s:02},{ms:03}'

def render(out,voice='en-us',audio_dir=None,provider='espeak',model=None,voices=None,
           voice_id='am_michael',speed=1.07,cache_dir=None,pronunciations=None,
           pause_seconds=.18):
    out=Path(out); out.parent.mkdir(parents=True,exist_ok=True)
    for exe in ('ffmpeg','ffprobe'):
        if not shutil.which(exe): raise RuntimeError('Install '+exe)
    if not 0 <= pause_seconds <= 2: raise ValueError('Pause must be 0 to 2 seconds')
    if audio_dir:
        speaker=DirectoryVoice(audio_dir); provider='directory'
    elif provider=='kokoro':
        speaker=KokoroVoice(model or os.getenv('REEL_KOKORO_MODEL','~/.cache/reelengine/kokoro-v1.0.onnx'),
                            voices or os.getenv('REEL_KOKORO_VOICES','~/.cache/reelengine/voices-v1.0.bin'),
                            voice_id=voice_id,speed=speed,cache_dir=cache_dir,
                            pronunciations=load_pronunciations(pronunciations))
    elif provider=='espeak':
        es=shutil.which('espeak-ng') or shutil.which('espeak')
        if not es: raise RuntimeError('Install espeak-ng or provide phrase WAVs')
        speaker=EspeakVoice(es,voice)
    else: raise ValueError('Unknown voice provider')
    with tempfile.TemporaryDirectory(prefix='reel-') as tmp:
        tmp=Path(tmp); pcm=bytearray(); spans=[]; subs=[]; total=0
        for i,(_,_,phrases,_) in enumerate(LESSON):
            for j,s in enumerate(phrases):
                key=f'{i+1:02}-{j+1:02}'; norm=tmp/f'{key}-norm.wav'
                src=speaker.synthesize(s,tmp/f'{key}.wav',key) if provider=='directory' else speaker.synthesize(s,tmp/f'{key}.wav')
                run(['ffmpeg','-v','error','-y','-i',str(src),'-ar',str(SR),'-ac','1','-c:a','pcm_s16le',str(norm)])
                with wave.open(str(norm),'rb') as f: data=f.readframes(f.getnframes())
                duration=len(data)/(2*SR); n=math.ceil((duration+pause_seconds)*FPS)
                if not .3<=duration<=25: raise ValueError('Unexpected phrase audio duration')
                pcm.extend(data); pcm.extend(b'\0'*(n*(SR//FPS)*2-len(data)))
                subs.append(f'{len(subs)+1}\n{stamp(total/FPS)} --> {stamp((total+n)/FPS)}\n{s}\n'); spans.append((i,j,n,total)); total+=n
        audio=tmp/'voice.wav'
        with wave.open(str(audio),'wb') as f: f.setparams((1,2,SR,0,'NONE','not compressed')); f.writeframes(pcm)
        part=tmp/'video.mp4'; cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',str(audio),'-c:v','libx264','-preset','veryfast','-crf','20','-threads','4','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-af','loudnorm=I=-17:TP=-3:LRA=11','-movflags','+faststart','-shortest',str(part)]
        proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        try:
            for i,j,n,start in spans:
                print(f'Render scene {i+1}/{len(LESSON)} phrase {j+1}',flush=True); base,arrows=layout(i,j)
                for k in range(n):
                    image=frame(base,arrows,k/FPS,(start+k)/total,(i,j))
                    proc.stdin.write(image.tobytes())
            proc.stdin.close()
            if proc.wait(): raise RuntimeError('Encoder failed')
        finally:
            if not proc.stdin.closed: proc.stdin.close()
            if proc.poll() is None: proc.kill(); proc.wait()
        shutil.copyfile(part,out)
    out.with_suffix('.srt').write_text('\n'.join(subs),encoding='utf-8')
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration:stream=codec_name,codec_type,width,height,r_frame_rate','-of','json',str(out)]))
    report={'draft':True,'api_calls':0,'voice':voice_id if provider=='kokoro' else provider,'subtitle_timing':'phrase audio boundaries; not word-aligned','review':'technical and creative human review required','source':'DDIA second edition, ch. 6; PostgreSQL warm standby docs','probe':probe}
    out.with_suffix('.report.json').write_text(json.dumps(report,indent=2)); print(json.dumps(report,indent=2))
    cover,_=layout(0,0)
    cover.save(out.with_name(out.stem+'.thumbnail.png'))
    out.with_name(out.stem+'.caption.txt').write_text(
        'Saved on the primary. Old value from the replica. A successful write and a stale read can both be true.\n\n'
        'See how replication lag breaks read-your-writes, then compare reading from the primary with waiting for the replica. '
        'Which reads in your service need the latest value?\n\n#BackendEngineering #DistributedSystems #Databases\n',encoding='utf-8')
    out.with_name(out.stem+'.sources.txt').write_text(
        'Designing Data-Intensive Applications, Second Edition, Chapter 6: asynchronous replication and reading your own writes. Reference only; no book text reproduced.\n'
        'PostgreSQL documentation, Log-Shipping Standby Servers: https://www.postgresql.org/docs/current/warm-standby.html\n'
        'MongoDB documentation, Read Isolation, Consistency, and Recency: https://www.mongodb.com/docs/manual/core/read-isolation-consistency-recency/\n'
        'Illustrative version numbers 41 and 42 are not PostgreSQL WAL LSNs.\n',encoding='utf-8')
    out.with_name(out.stem+'.objectives.json').write_text(json.dumps({
        'topic':'Replication lag and read-your-writes',
        'prerequisites':['Primary-replica databases','HTTP request and response flow'],
        'learning_objectives':['Explain why a successful primary write can be followed by a stale replica read',
                               'Compare primary routing with waiting for a replica to catch up',
                               'Choose freshness requirements for an address confirmation and analytics dashboard'],
        'technical_assumptions':['One primary and asynchronous replication','No failover or concurrent address update',
                                 'Versions 41 and 42 are illustrative ordered positions']},indent=2)+'\n',encoding='utf-8')
    out.with_name(out.stem+'.cost.json').write_text(json.dumps({'api_calls':0,'api_cost_usd':0,'paid_services_used':False},indent=2)+'\n',encoding='utf-8')
    from qa import audit
    quality=audit(out)
    out.with_name(out.stem+'.qa.json').write_text(json.dumps(quality,indent=2)+'\n',encoding='utf-8')
    if not quality['media_pass']: raise RuntimeError('Rendered video failed the automated media gate')

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--output',default='drafts/replication-lag.mp4'); p.add_argument('--voice',default='en-us'); p.add_argument('--audio-dir',help='Locally produced WAVs named 01-01.wav through 07-02.wav'); p.add_argument('--provider',choices=('espeak','kokoro'),default='espeak'); p.add_argument('--model'); p.add_argument('--voices'); p.add_argument('--voice-id',default='am_michael'); p.add_argument('--speed',type=float,default=1.07); p.add_argument('--cache-dir'); p.add_argument('--pronunciations',help='JSON map of spoken-only literal replacements'); p.add_argument('--pause-seconds',type=float,default=.18); p.add_argument('--preview',action='store_true'); a=p.parse_args()
    if a.preview:
        out=Path(a.output); out.parent.mkdir(parents=True,exist_ok=True); im,ar=layout(3,1); frame(im,ar,.3,.5).save(out)
    else: render(a.output,a.voice,a.audio_dir,a.provider,a.model,a.voices,a.voice_id,a.speed,a.cache_dir,a.pronunciations,a.pause_seconds)
if __name__=='__main__': main()
