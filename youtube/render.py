#!/usr/bin/env python3
"""Generate original GameXOS motion-graphic promos, never fake demo footage."""
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageFont

OUT = Path('youtube-out')
FONT_DIR = Path('/usr/share/fonts/truetype/dejavu')
FORMATS = {'video': (1920, 1080), 'shorts': (1080, 1920)}


def metadata():
    tag = os.environ.get('RELEASE_TAG', '').strip()
    if not tag:
        return dict(key='gamexios-coming-soon-v1', title='GameXIOS — Coming Soon...',
                    description='An upcoming project from GameXOS. Teaser only; no release date or device compatibility is announced.\nhttps://github.com/GameXOS/OneiOS',
                    scenes=[('GameXIOS', 'Coming soon.....'), ('A new chapter', 'From the GameXOS project'), ('Follow development', 'github.com/GameXOS/OneiOS')])
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,100}', tag):
        raise SystemExit('Invalid release tag')
    release = json.loads(subprocess.check_output(['gh', 'release', 'view', tag, '--repo', os.environ['GITHUB_REPOSITORY'], '--json', 'name,tagName,isDraft,url'], text=True))
    if release['isDraft'] or release['tagName'] != tag:
        raise SystemExit('A published release is required')
    title = ' '.join((release['name'] or tag).split())[:85]
    url = release['url']
    return dict(key=tag, title=title, description=f'{title}\nExperimental preview; check the release for device compatibility and known limitations.\n{url}',
                scenes=[(title, 'New release'), ('Experimental preview', 'Check device compatibility'), ('Release available', 'github.com/GameXOS/OneiOS/releases')])


def panel(path, w, h, headline, subtitle, index):
    # Draw at full resolution; a small raster generates the smooth gradient cheaply.
    low = Image.new('RGB', (192, 192))
    pix = low.load()
    for y in range(192):
        for x in range(192):
            a = math.exp(-(((x-144)/100)**2 + ((y-44)/90)**2))
            b = math.exp(-(((x-40)/90)**2 + ((y-151)/86)**2))
            pix[x, y] = (int(5+33*a+14*b), int(9+33*a+28*b), int(20+84*a+80*b))
    image = low.resize((w,h), Image.Resampling.BICUBIC)
    draw = ImageDraw.Draw(image)
    unit = min(w,h) / 1080
    def font(n, bold=False):
        return ImageFont.truetype(str(FONT_DIR/('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')), max(12, int(n*unit)))
    def centered(text, y, initial, color, bold=False):
        size = initial
        f = font(size, bold)
        while draw.textlength(text, font=f) > w*0.82 and size > 20:
            size -= 2
            f = font(size, bold)
        draw.text((w/2, y), text, font=f, fill=color, anchor='mm')
    cx, cy = w//2, int(h*.29)
    # Original cut-ring emblem and blue/cyan accent; no third-party brand assets.
    r = int(104*unit)
    for f, start, end, color in [(1, 215, 338, '#8EACFF'), (.83, 30, 152, '#C5B7FF'), (.66, 188, 316, '#60E9EC')]:
        rr=int(r*f)
        draw.arc((cx-rr,cy-rr,cx+rr,cy+rr),start,end,fill=color,width=max(2,int(9*unit)))
    centered(headline, h*.49, 120 if len(headline)<12 else 82, '#F5F8FF', True)
    centered(subtitle, h*.60, 40, '#C1CFEC')
    centered('GameXOS', h*.815, 28, '#B8CFFF', True)
    dot_y = int(h*.86)
    for i in range(3):
        x=int(w/2+(i-1)*26*unit); rr=int(4*unit)
        draw.ellipse((x-rr,dot_y-rr,x+rr,dot_y+rr),fill='#67E5F6' if i==index else '#495477')
    image.save(path)


def run(*args):
    subprocess.run(args, check=True)


def render(name, size, scenes):
    w,h = size
    with tempfile.TemporaryDirectory() as tmp:
        files=[]
        for i,(title,sub) in enumerate(scenes):
            src=Path(tmp)/f'{i}.png'; dst=Path(tmp)/f'{i}.mp4'
            panel(src,w,h,title,sub,i)
            run('ffmpeg','-hide_banner','-loglevel','error','-y','-loop','1','-framerate','30','-i',str(src),'-t','5','-vf','fade=t=in:st=0:d=0.55,fade=t=out:st=4.45:d=0.55','-c:v','libx264','-threads','2','-preset','fast','-crf','20','-pix_fmt','yuv420p','-an',str(dst))
            files.append(dst)
        listing=Path(tmp)/'concat.txt'
        listing.write_text(''.join(f"file '{p.name}'\n" for p in files))
        out=OUT/f'gamexos-{name}.mp4'
        run('ffmpeg','-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i',str(listing),'-c','copy','-movflags','+faststart',str(out))
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(out)],text=True))
    stream=next(s for s in info['streams'] if s['codec_type']=='video')
    assert out.stat().st_size>10000 and (stream['width'],stream['height'])==size and stream['codec_name']=='h264'
    assert 14.9<=float(info['format']['duration'])<=15.1
    # Decode every frame to detect corruption, not just file existence.
    run('ffmpeg','-hide_banner','-v','error','-xerror','-i',str(out),'-f','null','-')
    print(f'Verified {out}: {w}x{h}, 15 seconds, H.264')


if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    meta=metadata()
    for name,size in FORMATS.items():
        render(name,size,meta['scenes'])
    (OUT/'metadata.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n')
