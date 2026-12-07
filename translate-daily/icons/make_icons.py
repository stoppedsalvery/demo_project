from pathlib import Path

from PIL import Image, ImageDraw

PAPER = (244, 244, 240, 255)
EDGE = (150, 154, 162, 255)
BAND = (120, 126, 138, 255)
LINE = (188, 192, 200, 255)
FOLD = (214, 216, 220, 255)


def notepad(size: int) -> Image.Image:
    big = 1024
    image = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    left, top, right, bottom = 170, 90, 854, 934
    fold = 190
    draw.polygon([(left, top), (right, top), (right, bottom - fold), (right - fold, bottom), (left, bottom)], fill=EDGE)
    draw.polygon([(left + 22, top + 22), (right - 22, top + 22), (right - 22, bottom - fold - 9),
                  (right - fold - 9, bottom - 22), (left + 22, bottom - 22)], fill=PAPER)
    draw.rectangle((left + 22, top + 22, right - 22, top + 190), fill=BAND)
    for y in range(330, bottom - 120, 120):
        end = right - 90 if y < bottom - fold - 40 else right - fold - 60
        draw.rounded_rectangle((left + 90, y, end, y + 34), radius=17, fill=LINE)
    draw.polygon([(right - 22, bottom - fold - 9), (right - fold - 9, bottom - 22), (right - fold - 9, bottom - fold - 9)], fill=FOLD)
    return image.resize((size, size), Image.LANCZOS)


out = Path(__file__).parent
for size in (16, 32, 48, 128):
    notepad(size).save(out / f"icon{size}.png")
print("ok")
