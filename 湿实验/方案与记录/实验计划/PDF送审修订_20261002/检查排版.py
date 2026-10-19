"""Compare all rendered pages with the original and build review contact sheets."""
from pathlib import Path
import json
from PIL import Image, ImageChops, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / 'PDF导出_20261002' / '预览'
NEW = HERE / '预览'
pages = sorted(NEW.glob('页面-*.png'))
assert len(pages) == 19
checks = []
for current in pages:
    with Image.open(current) as a, Image.open(OLD / current.name) as b:
        assert a.size == b.size
        same = ImageChops.difference(a.convert('RGB'), b.convert('RGB')).getbbox() is None
        checks.append({'page': current.name, 'pixel_identical': same})
assert all(row['pixel_identical'] for row in checks), checks
font = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf', 18)
for offset in range(0, len(pages), 4):
    sheet = Image.new('RGB', (1448, 2040), '#DDE1E5')
    draw = ImageDraw.Draw(sheet)
    for index, path in enumerate(pages[offset:offset + 4]):
        with Image.open(path) as image:
            image = image.convert('RGB')
            image.thumbnail((694, 982))
            x = 16 + (index % 2) * 716
            y = 30 + (index // 2) * 1014
            draw.text((x, y - 24), f'Page {offset + index + 1}', font=font, fill='black')
            sheet.paste(image, (x, y))
    sheet.save(NEW / f'总览-{offset // 4 + 1}.png')
(HERE / '逐页排版核验.json').write_text(json.dumps(checks, ensure_ascii=False, indent=2))
print('All 19 rendered pages are pixel-identical to the original. Five contact sheets generated.')
