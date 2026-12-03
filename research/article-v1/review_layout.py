import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
from pypdf import PdfReader

folder = Path(__file__).resolve().parent
pages = sorted((folder/'build').glob('final-page-*.png'))
assert len(pages) >= 10
reader = PdfReader(folder/'build/main.pdf')
assert len(pages) == len(reader.pages), 'Use fresh final-page renders after the last build'
text = '\n\f\n'.join(page.extract_text() or '' for page in reader.pages)
(folder/'build/main.txt').write_text(text, encoding='utf-8')
assert '??' not in text and '\ufffd' not in text
assert 'Md Asif Iqbal' in text and 'Md Sakibul Islam' in text
for start in range(0, len(pages), 4):
    canvas = Image.new('RGB', (1280, 1740), 'white')
    draw = ImageDraw.Draw(canvas)
    for offset, path in enumerate(pages[start:start+4]):
        with Image.open(path) as original:
            preview = ImageOps.contain(original.convert('RGB'), (620, 820))
        x = (offset%2)*640 + (640-preview.width)//2
        y = (offset//2)*870 + 25
        canvas.paste(preview, (x, y))
        draw.text(((offset%2)*640+15, (offset//2)*870+5), path.stem, fill='black')
    canvas.save(folder/'build'/('contact-'+str(start//4+1)+'.png'))
print(json.dumps({'rendered_pages': len(pages), 'unresolved_reference_markers': False,
    'author_names': 'matched', 'contacts': (len(pages)+3)//4}, indent=2))
