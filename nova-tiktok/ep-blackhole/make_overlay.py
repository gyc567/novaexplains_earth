#!/usr/bin/env python3
"""4-times chart overlay: 720x1280 RGBA, semi-transparent glass panel <=65% screen."""
from PIL import Image, ImageDraw, ImageFont

W, H = 720, 1280
img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
REG = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
def f(path, size): return ImageFont.truetype(path, size)

# panel 640x660 = 41% of frame area
x0, y0, x1, y1 = 40, 150, 680, 810
d.rounded_rectangle([x0, y0, x1, y1], radius=28, fill=(8, 14, 34, 232), outline=(150, 200, 255, 220), width=3)
d.text((360, y0 + 48), "4 TIMES, ONE FALL", font=f(BOLD, 44), fill=(255, 255, 255, 255), anchor="mm")
d.text((360, y0 + 96), "掉进黑洞的 4 个时间 · 截图保存", font=f(BOLD, 30), fill=(255, 240, 200, 255), anchor="mm")

rows = [
    ("~3 hours", "falling to the edge", "约3小时坠落到视界", "NASA simulation 模拟"),
    ("FOREVER", "outside: never seen", "外面永远看不到越界", "relativity theory 理论"),
    ("12.8 sec", "after crossing: stretched", "越界后被拉长·意面化", "NASA simulation 模拟"),
    ("microsec", "toward the singularity", "微秒级冲向奇点", "simulation/theory 模拟/理论"),
]
ry = y0 + 150
for big, en, zh, tag in rows:
    d.rounded_rectangle([x0 + 24, ry, x1 - 24, ry + 104], radius=16, fill=(10, 18, 40, 170))
    d.text((x0 + 44, ry + 52), big, font=f(BOLD, 40), fill=(140, 220, 255, 255), anchor="lm")
    d.text((x0 + 268, ry + 30), en, font=f(BOLD, 25), fill=(255, 255, 255, 255), anchor="lm")
    d.text((x0 + 268, ry + 66), zh, font=f(REG, 26), fill=(255, 240, 200, 255), anchor="lm")
    d.text((x1 - 40, ry + 88), tag, font=f(REG, 19), fill=(190, 210, 240, 255), anchor="rm")
    ry += 118

d.text((360, y1 - 34), "Measured: 4.3M Suns · 27,000 ly away. The fall is a simulation.",
       font=f(REG, 21), fill=(210, 225, 250, 255), anchor="mm")
d.text((360, y1 - 8), "", font=f(REG, 10), anchor="mm")
img.save("workspace/alien-commerce/nova-tiktok/ep-blackhole/chart-overlay.png")
print("saved chart-overlay.png", img.size)
