"""ดาวน์โหลด PDF จากผู้เผยแพร่ เก็บแยกจากสำเนาภาพ ไม่ทับไฟล์เดิม"""
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile, BadZipFile
import json, hashlib, sys
from urllib.request import urlopen
from urllib.parse import urldefrag

root = Path(__file__).resolve().parent
sources = {s['id']: s for s in json.loads((root.parent/'data/sources.json').read_text())}
out = root/'originals'
out.mkdir(exist_ok=True)
errors = []
codes = sys.argv[1:] or [Path(line.split()[1]).stem for line in
                         (out/'SHA256SUMS').read_text().splitlines() if line.strip()]
if unknown := set(codes) - sources.keys():
    sys.exit('Unknown source IDs: ' + ', '.join(sorted(unknown)))

for code in codes:
    path = out/(code+'.pdf')
    try:
        if not path.exists():
            url, fragment = urldefrag(sources[code]['url'])
            with urlopen(url, timeout=120 if url.endswith('.zip') else 45) as f:
                data = f.read()
                print(code, f.geturl(), flush=True)
            if url.endswith('.zip'):
                with ZipFile(BytesIO(data)) as bundle:
                    data = bundle.read(fragment)
            if not data.startswith(b'%PDF-') or b'%%EOF' not in data[-4096:]:
                raise ValueError('invalid PDF')
            with path.open('xb') as file:
                file.write(data)
        else:
            print(code, 'existing local file', flush=True)
        print(hashlib.sha256(path.read_bytes()).hexdigest(), path.name)
    except (OSError,ValueError,BadZipFile,KeyError) as exc:
        errors.append(code)
        print(code, exc, file=sys.stderr)
if errors:
    sys.exit('Missing: '+', '.join(errors))
