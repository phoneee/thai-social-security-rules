"""Build the searchable reading copies locally. Requires Poppler and Tesseract tha+eng."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'markdown'
READ = """P50 P69 ACT58 MA68 TOR69 P65 SSO45 ACC59 TFPA67 CORE69 LS65B M40D61 CIT69
D41 F38 G58 RF38 G33 OCS35 D69 F68 SWU45 D67 RET2023 MFA67 AUD66 BP63 F42 D68S
G37 D60 B68 AUD67 ADV40A UND40A M40D68 ALIEN60 RET2024 RET2026 NL02 NL05 M40D54
JPSTAT PAY58 PAY55 PAY61 MAN40CORE J59B J50C J51C B39 KR69 M40D58 J57H
AR66 OFF67 FLOW67 CHILD67 IN69 AUD64 AUD68
RC65 RC69 REQ40H REQ40A REQ40B PLAN40 SW40H OS201 GSBREP DE69
RC65G RC65B RC68 REQ40J Q40G SSOAE BEL CA23 US16 FIN61 REG40H""".split()

# Legacy Thai glyph variants observed in these PDFs. Keep unidentified symbols visible.
THAI = str.maketrans({0xf700 + i: ch for i, ch in enumerate(' ิีึื่้๊๋์่้๊๋์ ็') if i and ch != ' '})
THAI.update({0xf710: 'ั', 0xf712: '็', 0xf713: '่', 0xf714: '้'})


def normalize(text):
    lines = [line.rstrip() for line in text.translate(THAI).replace('ํา', 'ำ').splitlines()]
    return re.sub(r'\n{3,}', '\n\n', '\n'.join(lines)).strip()


def extract(pdf):
    data = subprocess.check_output(['pdftotext', '-layout', str(pdf), '-']).decode()
    pages = data.split('\f')
    if pages[-1] == '':
        pages.pop()
    info = subprocess.check_output(['pdfinfo', str(pdf)]).decode()
    if len(pages) != int(re.search(r'^Pages:\s+(\d+)', info, re.M)[1]):
        raise ValueError(f'Page count mismatch in {pdf}')
    return pages


def needs_ocr(key, text):
    # ACC59 uses an unreliable text layer even on some pages with many glyphs.
    minimum = 260 if key in ('ADV40A', 'UND40A') else 90
    # Gazette fonts sometimes map Thai letters to ASCII control characters.
    if re.search(r'[\x00-\x08\x0e-\x1f]', text) or key in ('RC65', 'SW40H', 'RC65G', 'RC65B', 'RC68', 'Q40G', 'REQ40J', 'SSOAE'):
        return True
    return key == 'ACC59' or len(re.sub(r'\s', '', text)) < minimum


def recognize(pdf, number):
    image = subprocess.check_output(['pdftoppm', '-singlefile', '-f', str(number),
                                     '-scale-to', '2350', '-gray', str(pdf)])
    if pdf.stem == 'ACC59' and number in (147, 154, 155, 156, 211, 246, 247, 254):
        image = subprocess.check_output(['magick', 'pgm:-', '-rotate', '90', 'pgm:-'], input=image)
    return subprocess.check_output(['tesseract', 'stdin', 'stdout', '-l', 'tha+eng', '--psm', '6'],
                                   input=image, env={**os.environ, 'OMP_THREAD_LIMIT': '1'}).decode()


def render(pdf, source, digest, pool):
    key = pdf.stem
    notes = json.loads((ROOT/'reading-notes.json').read_text()).get(key, {})
    pages = extract(pdf)
    url = source['url'].split('#')[0]
    link = '../' + pdf.relative_to(ROOT).as_posix()
    body = [f"# {key} · {source['title']}", f'[PDF]({link}) · [ต้นทาง]({url}) · [สารบัญ](README.md)',
            f'SHA-256 ของ PDF `{digest}`', f'จำนวนหน้า PDF {len(pages)}',
            'สำเนาค้นข้อความอัตโนมัติ ตรวจอัตรา วันที่ ตาราง และเงื่อนไขกับภาพ PDF เสมอ']
    tasks = {i: pool.submit(recognize, pdf, i) for i, t in enumerate(pages, 1) if needs_ocr(key, t)}
    for i, text in enumerate(pages, 1):
        if i in tasks:
            text = tasks[i].result()
        text = normalize(text)
        method = 'OCR tha+eng' if i in tasks else 'ชั้นข้อความ'
        body += [f'## หน้า PDF {i}', f'[เปิดหน้า {i}]({link}#page={i}) · {method}']
        if str(i) in notes:
            body.append('> **สรุปจากภาพต้นฉบับ** ' + notes[str(i)])
        if key == 'ACC59' and i in (151, 152, 154, 155, 156, 189, 190):
            body.append('งดแสดงข้อความรายบุคคล ใช้สรุปที่ตรวจจากภาพด้านบน')
        elif not text:
            body.append('อ่านตัวอักษรไม่ได้หรือเป็นหน้าว่าง โปรดตรวจ PDF')
        else:
            # A code block protects columns, form fields and literal Markdown/HTML from rendering.
            fence = '`' * max([3] + [len(x) + 1 for x in re.findall(r'`+', text)])
            body.append(f'{fence}text\n{text}\n{fence}')
    return '\n\n'.join(body) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--force', nargs='*', default=[], help='rebuild the specified source IDs')
    parser.add_argument('--check', action='store_true', help='verify PDF hashes and page markers without OCR')
    args = parser.parse_args()
    sources = {r['id']: r for r in json.loads((ROOT.parent/'data/sources.json').read_text())}
    files = {}
    for folder in ('originals', 'pages'):
        for p in (ROOT/folder).glob('*.pdf'):
            files.setdefault(p.stem, p)  # Prefer a full PDF over a same-name page excerpt.
    selected = sorted(set(READ) & files.keys())
    if not selected or set(args.force) - set(selected):
        parser.error('Check the source IDs and available PDFs')
    if not args.check:
        OUT.mkdir(exist_ok=True)
    index = ['# คลังข้อความสำหรับค้นกฎ', '',
             'แยกตามหน้า PDF ใช้ค้นคำและเปิดภาพต้นฉบับเพื่อตรวจทาน ตารางและตัวเลขอาจคลาดจากการอ่านอัตโนมัติ',
             '', 'ใช้ `python3 archive/pdf_to_markdown.py --check` ตรวจสำเนา และ `--force P50` เมื่อต้องการอ่านฉบับนั้นใหม่',
             '', '| รหัส | หน้า | OCR | เอกสาร |', '|---|---:|---:|---|']
    total = ocr = 0
    with ThreadPoolExecutor(args.jobs) as pool:
        for key in selected:
            pdf, dest = files[key], OUT/(key+'.md')
            digest = sha256(pdf.read_bytes()).hexdigest()
            data = dest.read_text() if dest.exists() else ''
            if digest not in data[:1500] or key in args.force:
                if args.check:
                    raise ValueError(f'Out of date or missing Markdown for {key}')
                data = render(pdf, sources[key], digest, pool)
                with TemporaryDirectory(dir=OUT) as tmp:
                    path = Path(tmp)/dest.name
                    path.write_text(data)
                    path.replace(dest)
            count = int(re.search(r'^จำนวนหน้า PDF (\d+)$', data, re.M)[1])
            marks = re.findall(r'^## หน้า PDF (\d+)$', data, re.M)
            if args.check:
                actual = int(re.search(r'^Pages:\s+(\d+)', subprocess.check_output(
                    ['pdfinfo', str(pdf)]).decode(), re.M)[1])
                if actual != count or any(f'../{pdf.parent.name}/{pdf.name}#page={n})' not in data
                                          for n in range(1, actual + 1)):
                    raise ValueError(f'Page count or source link mismatch in {dest}')
            if list(map(int, marks)) != list(range(1, count+1)):
                raise ValueError(f'Page markers out of order in {dest}')
            n = data.count(' · OCR tha+eng\n')
            total += count
            ocr += n
            index.append(f"| [{key}]({key}.md) | {count} | {n} | {sources[key]['title']} |")
    print(f'{len(selected)} PDFs, {total} pages, {ocr} OCR')
    content = '\n'.join(index)+'\n'
    if args.check:
        if content != (OUT/'README.md').read_text():
            raise ValueError('Index out of date')
    else:
        (OUT/'README.md').write_text(content)


if __name__ == '__main__':
    main()
