"""Boards for the tram (system python3 + Pillow): roof advertisement and route board, zh and en.

  python3 blender/tram_textures.py   -> assets-src/street/tram_boards_{zh,en}.png, public/images/tram_boards_en.png

Top half: roof advertising board. Nanyang Brothers Tobacco (南洋兄弟煙草公司) advertised widely in 1920s
Shanghai; putting it on this car is reconstruction. Bottom quarter: route 1, Bubbling Well (Jing'an Temple)
to the Bund along Nanking Road (Wikipedia, Trams in Shanghai). Traditional characters.
"""
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "assets-src", "street")
PUB = os.path.join(os.path.dirname(HERE), "public", "images")
SONG = "/System/Library/Fonts/Supplemental/Songti.ttc"
SERIF = "/System/Library/Fonts/Supplemental/Georgia Bold.ttf"
TEXT = {
    # horizontal Chinese of 1925 reads right to left, so the strings are stored reversed:
    # 南洋兄弟煙草公司 / "1 靜安寺 至 外灘" (route 1, Jing'an Temple to the Bund)
    "zh": ("南洋兄弟煙草公司"[::-1], "灘外 至 寺安靜  1"),
    "en": ("NANYANG BROTHERS TOBACCO", "1  BUBBLING WELL - BUND"),
}
for lang, (ad, route) in TEXT.items():
    W, H = 1024, 512
    img = Image.new("RGB", (W, H), (226, 217, 192))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, H // 2), fill=(232, 224, 200))
    d.rectangle((8, 8, W - 8, H // 2 - 8), outline=(120, 32, 26), width=8)
    f = ImageFont.truetype(SONG, 112, index=6) if lang == "zh" else ImageFont.truetype(SERIF, 64)
    d.text((W / 2, H / 4), ad, font=f, fill=(140, 30, 24), anchor="mm")
    d.rectangle((0, H * 3 // 4, W, H), fill=(28, 26, 24))
    f = ImageFont.truetype(SONG, 96, index=6) if lang == "zh" else ImageFont.truetype(SERIF, 72)
    d.text((W / 2, H * 7 // 8), route, font=f, fill=(236, 228, 206), anchor="mm")
    img.save(os.path.join(OUT, f"tram_boards_{lang}.png"))
    if lang == "en":
        img.save(os.path.join(PUB, "tram_boards_en.png"))
print("tram boards ok")
