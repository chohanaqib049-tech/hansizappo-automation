import json, math, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"output"
WORK=OUT/"fantasy-scenes"
MODEL=ROOT/"models"/"ur_PK-fasih-medium.onnx"
W,H=1280,720

def run(cmd):
    subprocess.run(cmd,check=True)

def font(size,bold=False):
    choices=["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
             "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"]
    for p in choices:
        if Path(p).exists(): return ImageFont.truetype(p,size)
    return ImageFont.load_default()

def gradient(top,bottom):
    im=Image.new("RGB",(W,H)); px=im.load()
    for y in range(H):
        t=y/(H-1); c=tuple(int(top[i]*(1-t)+bottom[i]*t) for i in range(3))
        for x in range(W): px[x,y]=c
    return im

def glow(draw,x,y,r,color):
    for k in range(5,0,-1):
        rr=r+k*13
        draw.ellipse((x-rr,y-rr,x+rr,y+rr),fill=tuple(max(0,min(255,int(v*(0.12/k)))) for v in color))
    draw.ellipse((x-r,y-r,x+r,y+r),fill=color)

def kid(draw,x,y,kind,scale=1):
    # Consistent original characters: Haleema wears coral/pink; Momin wears teal/blue.
    if kind=="haleema":
        coat=(242,116,151); hair=(65,38,35)
    else:
        coat=(55,165,205); hair=(45,35,30)
    r=int(39*scale)
    draw.ellipse((x-r,y-r*2.05,x+r,y),fill=(242,190,151),outline=(255,230,210),width=max(1,int(3*scale)))
    draw.pieslice((x-r-5,y-r*2.2,x+r+5,y-r*.55),180,360,fill=hair)
    draw.rounded_rectangle((x-int(45*scale),y-int(4*scale),x+int(45*scale),y+int(115*scale)),radius=int(22*scale),fill=coat,outline=(255,230,225),width=max(1,int(3*scale)))
    ey=int(y-r*1.12); ex=int(14*scale)
    for xx in (x-ex,x+ex):
        draw.ellipse((xx-4*scale,ey-4*scale,xx+4*scale,ey+4*scale),fill=(35,35,45))
    draw.arc((x-13*scale,y-r*.95,x+13*scale,y-r*.55),5,175,fill=(120,55,55),width=max(1,int(2*scale)))
    draw.line((x-25*scale,y+105*scale,x-42*scale,y+155*scale),fill=(35,35,45),width=max(1,int(9*scale)))
    draw.line((x+25*scale,y+105*scale,x+42*scale,y+155*scale),fill=(35,35,45),width=max(1,int(9*scale)))

def zuzu(draw,x,y,scale=1):
    r=int(48*scale)
    draw.ellipse((x-r,y-r,x+r,y+r),fill=(150,225,180),outline=(235,255,225),width=4)
    draw.polygon([(x-r*.65,y-r*.65),(x-r*1.1,y-r*1.6),(x-r*.1,y-r*.9)],fill=(100,190,160))
    draw.polygon([(x+r*.65,y-r*.65),(x+r*1.1,y-r*1.6),(x+r*.1,y-r*.9)],fill=(100,190,160))
    for xx in (x-17*scale,x+17*scale):
        draw.ellipse((xx-7*scale,y-9*scale,xx+7*scale,y+9*scale),fill=(35,50,55))
    draw.arc((x-18*scale,y-4*scale,x+18*scale,y+24*scale),0,180,fill=(50,90,70),width=3)
    draw.ellipse((x-r*.85,y+r*.35,x-r*.2,y+r*1.05),fill=(110,190,235))
    draw.ellipse((x+r*.2,y+r*.35,x+r*.85,y+r*1.05),fill=(110,190,235))

def dragon(draw,x,y,scale=1,evil=False):
    body=(75,63,110) if evil else (100,190,220)
    wing=(45,35,80) if evil else (85,145,195)
    r=int(75*scale)
    draw.ellipse((x-r,y-r*.25,x+r,y+r*.95),fill=body,outline=(230,220,255),width=3)
    draw.ellipse((x+r*.35,y-r*.85,x+r*1.25,y+r*.05),fill=body,outline=(230,220,255),width=3)
    draw.polygon([(x-r*.3,y),(x-r*1.9,y-r*1.6),(x-r*.9,y+r*.5)],fill=wing)
    draw.polygon([(x+r*.25,y),(x+r*1.8,y-r*1.5),(x+r*.9,y+r*.5)],fill=wing)
    draw.polygon([(x+r*.65,y-r*.75),(x+r*.7,y-r*1.45),(x+r*1.0,y-r*.8)],fill=body)
    draw.polygon([(x+r*1.05,y-r*.72),(x+r*1.3,y-r*1.35),(x+r*1.3,y-r*.5)],fill=body)
    eye=(255,70,65) if evil else (255,245,190)
    draw.ellipse((x+r*.75,y-r*.5,x+r*.88,y-r*.35),fill=eye)
    draw.arc((x+r*.65,y-r*.05,x+r*1.18,y+r*.3),5,150,fill=(30,25,35),width=3)

def make_scene(kind,caption,path,idx,total):
    palettes={
      "book":((10,18,50),(50,32,92)),"portal":((8,20,55),(28,45,105)),
      "kingdom":((35,80,130),(115,170,190)),"friends":((35,90,120),(95,175,155)),
      "warning":((22,12,42),(95,30,55)),"powers":((15,30,75),(65,45,125)),
      "battle":((25,10,45),(110,35,45)),"team":((25,70,100),(85,150,160)),
      "crystal":((12,35,70),(70,105,150)),"cliff":((8,10,35),(45,18,65))}
    im=gradient(*palettes.get(kind,((10,20,50),(50,45,100))))
    d=ImageDraw.Draw(im,"RGBA")
    # stars and floating magical particles
    for i in range(190):
        x=(i*197+idx*83)%W; y=(i*113+idx*47)%H
        rr=1+(i%3)
        d.ellipse((x-rr,y-rr,x+rr,y+rr),fill=(220,235,255,120+(i%100)))
    # layered fantasy hills and floating islands
    d.polygon([(0,520),(170,390),(330,520),(510,360),(720,520),(920,385),(1100,520),(1280,410),(1280,720),(0,720)],fill=(22,38,76,255))
    d.polygon([(0,610),(230,490),(450,610),(690,470),(930,620),(1120,500),(1280,590),(1280,720),(0,720)],fill=(13,25,54,255))
    if kind in ("book","portal"):
        d.rounded_rectangle((500,250,780,490),radius=22,fill=(105,65,30,255),outline=(245,200,100,255),width=9)
        d.polygon([(640,270),(640,465),(520,440),(520,260)],fill=(244,218,150,255))
        d.polygon([(640,270),(640,465),(760,440),(760,260)],fill=(230,196,125,255))
        d.line((640,275,640,465),fill=(110,65,30,255),width=6)
        d.ellipse((610,335,670,395),outline=(170,90,35,255),width=7)
        if kind=="portal":
            for r,c in [(205,(75,150,255,90)),(160,(130,90,255,130)),(115,(235,190,255,180))]:
                d.ellipse((640-r,350-r,640+r,350+r),outline=c,width=18)
            glow(d,640,350,42,(190,220,255,255))
        kid(d,350,480,"haleema",.8); kid(d,930,480,"momin",.8)
    elif kind=="kingdom":
        for x,y in [(180,350),(1030,300),(820,430)]:
            d.polygon([(x-120,y+70),(x-80,y-70),(x,y-130),(x+80,y-70),(x+120,y+70)],fill=(80,115,150,255),outline=(190,225,245,255))
            d.rectangle((x-55,y+25,x+55,y+150),fill=(40,65,100,255))
        dragon(d,830,320,1.1,False); kid(d,370,490,"haleema",.85); kid(d,490,490,"momin",.85)
    elif kind=="friends":
        zuzu(d,790,430,1.25); dragon(d,1020,350,.8,False)
        kid(d,360,490,"haleema",.9); kid(d,500,490,"momin",.9)
    elif kind=="warning":
        dragon(d,850,360,2.0,True)
        d.polygon([(0,520),(320,280),(500,520)],fill=(45,20,55,255))
        kid(d,330,510,"haleema",.8); kid(d,470,510,"momin",.8)
    elif kind=="powers":
        kid(d,450,470,"haleema",1.2); kid(d,760,470,"momin",1.2)
        glow(d,450,360,55,(255,205,80,255)); glow(d,760,360,55,(70,180,255,255))
        for i in range(8):
            d.arc((350-i*8,250-i*8,550+i*8,470+i*8),190,330,fill=(255,215,95,160),width=5)
            d.arc((660-i*8,250-i*8,860+i*8,470+i*8),10,150,fill=(90,190,255,160),width=5)
        zuzu(d,1020,470,.8)
    elif kind=="battle":
        dragon(d,900,310,1.9,True); kid(d,360,500,"haleema",.95); kid(d,510,500,"momin",.95)
        for i in range(5):
            d.arc((380-i*25,250-i*25,850+i*10,590+i*5),190,345,fill=(255,205,85,170),width=7)
        glow(d,640,390,55,(100,185,255,210))
    elif kind=="team":
        kid(d,380,500,"haleema",.95); kid(d,520,500,"momin",.95); zuzu(d,760,440,1.0); dragon(d,1030,350,.8,False)
        d.polygon([(0,580),(350,460),(650,580),(980,440),(1280,560),(1280,720),(0,720)],fill=(20,55,75,255))
    elif kind=="crystal":
        d.polygon([(640,170),(735,330),(680,520),(600,520),(545,330)],fill=(105,220,255,220),outline=(235,255,255,255))
        glow(d,640,350,75,(100,210,255,150)); kid(d,350,500,"haleema",.9); kid(d,500,500,"momin",.9)
    elif kind=="cliff":
        dragon(d,1010,340,1.7,True); kid(d,340,500,"haleema",.9); kid(d,480,500,"momin",.9)
        d.polygon([(800,580),(900,430),(1000,580)],fill=(45,20,55,255))
    # caption panel
    d.rounded_rectangle((35,35,610,120),radius=18,fill=(0,0,0,120),outline=(255,255,255,60),width=2)
    d.text((60,55),caption,font=font(34,True),fill=(255,255,255,255))
    d.text((42,675),f"Haleema & Momin  |  Episode 1  |  Scene {idx:02d}/{total:02d}",font=font(19),fill=(210,225,245,220))
    im.convert("RGB").save(path,quality=94)

def voice(text,dest):
    run([sys.executable,"-m","piper","-m",str(MODEL),"-f",str(dest),"--",text])

def duration(path):
    p=subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(path)],check=True,capture_output=True,text=True)
    return float(p.stdout.strip())

def main():
    if len(sys.argv)!=2: raise SystemExit("Usage: python scripts/build_fantasy_episode.py episodes/haleema-momin-episode-001.json")
    data=json.loads((ROOT/sys.argv[1]).read_text(encoding="utf-8"))
    OUT.mkdir(exist_ok=True); WORK.mkdir(parents=True,exist_ok=True)
    rendered=[]
    for i,s in enumerate(data["segments"],1):
        audio=WORK/f"voice-{i:02d}.wav"; image=WORK/f"scene-{i:02d}.png"; clip=WORK/f"clip-{i:02d}.mp4"
        voice(s["text_urdu"],audio)
        make_scene(s["visual"],s["caption"],image,i,len(data["segments"]))
        secs=duration(audio); frames=max(1,round(secs*25))
        # Slow cinematic camera drift, animated light flicker and particles from scene artwork.
        run(["ffmpeg","-y","-loop","1","-framerate","25","-i",str(image),"-i",str(audio),"-t",f"{secs:.3f}",
             "-vf","zoompan=z='min(zoom+0.00055,1.045)':x='iw/2-(iw/zoom/2)+sin(on/55)*5':y='ih/2-(ih/zoom/2)+cos(on/70)*4':d=1:s=1280x720:fps=25,format=yuv420p",
             "-map","0:v:0","-map","1:a:0","-c:v","libx264","-preset","veryfast","-crf","21","-r","25","-c:a","aac","-b:a","128k","-shortest",str(clip)])
        rendered.append(clip)
    listing=WORK/"concat.txt"
    listing.write_text("".join(f"file '{p.as_posix()}'\n" for p in rendered),encoding="utf-8")
    title="Haleema-Momin-Ep1-Jadui-Kitaab-Dragon-Kingdom"
    final=OUT/f"{title}.mp4"
    run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(listing),"-c","copy",str(final)])
    secs=duration(final)
    print(f"VIDEO_READY={final}")
    print(f"DURATION_SECONDS={secs:.2f}")

if __name__=="__main__": main()
