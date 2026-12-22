from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import json

SERIF = "/workspace/work_pmo/fonts/NotoSerifKR-Bold.ttf"
SANS = "/workspace/.fonts/NotoSansCJKkr-fixed.otf"
OUT = Path("docs/og"); OUT.mkdir(parents=True, exist_ok=True)
W, H = 1200, 630
INK=(30,35,46); GOLD=(154,116,52); RED=(168,52,42); PAPER=(245,239,226); LINE=(205,191,166)

cfg = json.load(open("gift_config.json"))

def og(path, title, sub, tag=None):
    im = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(im)
    # subtle vertical texture
    for y in range(0, H, 6):
        d.line([(0,y),(W,y)], fill=(241,234,219))
    d.rectangle([28,28,W-28,H-28], outline=INK, width=3)
    d.rectangle([40,40,W-40,H-40], outline=(176,144,85), width=1)
    f_k = ImageFont.truetype(SANS, 26)
    f_t = ImageFont.truetype(SERIF, 118)
    f_s = ImageFont.truetype(SERIF, 44)
    f_g = ImageFont.truetype(SANS, 30)
    d.text((84, 78), "GENRANK.COM  ·  2026-12-20 주  ·  AI 6곳", font=f_k, fill=GOLD)
    d.text((80, 150), title, font=f_t, fill=INK)
    d.text((84, 330), sub, font=f_s, fill=RED)
    if tag:
        d.text((84, 400), tag, font=f_g, fill=(75,82,97))
    d.text((84, H-96), "출처: GenRank.com · 1위 선물", font=f_g, fill=(75,82,97))
    im.save(path, quality=92)

og(OUT/"home.png", "1위 선물", "AI 6곳이 가장 많이 부른 선물 1위", "누구에게 드릴지 고르면, 선물 1위를 찾아드립니다")
for r in cfg["recipients"]:
    og(OUT/f"{r['id']}.png", f"{r['name']}께", "AI 6곳이 가장 많이 부른", "선물 1위 · " + r["tagline"])
print("og done", len(list(OUT.glob('*.png'))))
