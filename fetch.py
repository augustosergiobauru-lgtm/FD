"""Fetch pinned public source snapshots (build machine only)."""
import pathlib, urllib.request, zipfile, json, hashlib
ROOT=pathlib.Path(__file__).resolve().parent
RAW=ROOT/'raw'
RAW.mkdir(exist_ok=True)
manifest=json.loads((ROOT/'sources.json').read_text())
for name,meta in manifest.items():
    dest=RAW/meta['file']
    urllib.request.urlretrieve(meta['url'],dest)
    digest=hashlib.sha256()
    if name in ('clubs','leagues'):
        with zipfile.ZipFile(dest) as z:
            for entry in sorted(z.namelist()):
                if not entry.endswith('/'):
                    digest.update(entry.split('/',1)[1].encode()+b'\0'+z.read(entry)+b'\0')
    else: digest.update(dest.read_bytes())
    if digest.hexdigest()!=meta['sha256']:
        raise ValueError('Source digest mismatch: '+name)
    if name in ('clubs','leagues'):
        with zipfile.ZipFile(dest) as z: z.extractall(RAW)
        extracted=RAW/(''+name+'-'+meta['revision'])
        extracted.rename(RAW/(name+'-master'))
        (RAW/(name+'-tree.json')).write_text(json.dumps({'sha':meta['tree']}))
