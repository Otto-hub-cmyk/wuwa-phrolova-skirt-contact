"""Local-only texture reconstruction. Diff decoded texels, or compressed DDS blocks.
No network activity. Base and result signatures are verified separately.
"""
from pathlib import Path
import hashlib
import json
import lzma
import os
import numpy as np
from PIL import Image

PAIRS = (
    ('stocking-light', 'Components-3 t=b7d01975.dds', 'LegFabric-Linen-13-Light.dds'),
    ('stocking-colour', 'Components-2-3 t=d8121963.dds', 'LegFabric-Recital-16C-sRGB.png'),
    ('satin-normal', 'Components-4 t=d054db9b.dds', 'Phrolova-Recital-16C-Silk.dds'),
    ('satin-colour', 'Components-4 t=dd620352.dds', 'Phrolova-Recital-16C-White-sRGB.png'),
)

def sha(path):
    with Path(path).open('rb') as fh:
        return hashlib.file_digest(fh, 'sha256').hexdigest()

def stripes(im, rows=128):
    for y in range(0, im.height, rows):
        yield (0, y, im.width, min(im.height, y + rows))

def rgba(im, rect):
    return np.asarray(im.crop(rect).convert('RGBA'), dtype=np.uint8)

def signature(im):
    h = hashlib.sha256()
    for rect in stripes(im):
        h.update(rgba(im, rect).tobytes())
    return h.hexdigest()

def encode(original, target, folder):
    """Authoring utility. Store XOR differences only, never the source PNG/DDS itself."""
    meta = {}
    folder.mkdir(parents=True, exist_ok=True)
    for name, base, new in PAIRS:
        a, b = original/base, target/new
        path = folder/(name+'.xz')
        distance = 0
        item = dict(source=base, output=new, source_sha256=sha(a))
        with lzma.open(path, 'wb', preset=4) as fh:
            if new.endswith('.dds'):
                assert a.stat().st_size == b.stat().st_size
                item['mode'] = 'bc7-dds'
                with a.open('rb') as l, b.open('rb') as r:
                    while x := l.read(1 << 20):
                        y = r.read(len(x))
                        diff = np.frombuffer(x, 'u1') ^ np.frombuffer(y, 'u1')
                        distance += int(np.count_nonzero(diff))
                        fh.write(diff.tobytes())
                item.update(expected=sha(b), decoded_bytes=a.stat().st_size, changed_bytes=distance)
            else:
                item['mode'] = 'rgba'
                with Image.open(a) as l, Image.open(b) as r:
                    assert l.size == r.size and r.mode == 'RGBA'
                    output = hashlib.sha256()
                    for rect in stripes(l):
                        x, y = rgba(l, rect), rgba(r, rect)
                        delta = x ^ y
                        distance += int(np.count_nonzero(np.any(delta, axis=-1)))
                        output.update(y.tobytes())
                        fh.write(delta.tobytes())
                    item.update(size=l.size, decoded_bytes=l.width*l.height*4, expected=output.hexdigest(), changed_texels=distance)
        item.update(patch_sha256=sha(path), patch_bytes=path.stat().st_size)
        meta[name] = item
        print(name, item['patch_bytes'], distance, flush=True)
    (folder/'textures.json').write_text(json.dumps(meta, indent=2)+'\n', encoding='utf-8')

def restore(original, folder, target):
    """Write matching texture pairs into a fresh local build only."""
    original, folder, target = map(Path, (original, folder, target))
    doc = json.loads((folder/'textures.json').read_text(encoding='utf-8'))
    for name, base, new in PAIRS:
        item = doc[name]
        path, a, b = folder/(name+'.xz'), original/base, target/new
        if item['source'] != base or item['output'] != new or sha(a) != item['source_sha256']:
            raise ValueError(f'Incorrect base texture: {base}')
        if sha(path) != item['patch_sha256']:
            raise ValueError(f'Incorrect or incomplete patch: {path.name}')
        if b.exists():
            raise FileExistsError(b)
        with lzma.open(path, 'rb') as fh:
            if new.endswith('.dds'):
                with a.open('rb') as left, b.open('xb') as right:
                    while x := left.read(1 << 20):
                        v = fh.read(len(x))
                        if len(v) != len(x):
                            raise ValueError('Truncated DDS delta')
                        right.write((np.frombuffer(x, 'u1') ^ np.frombuffer(v, 'u1')).tobytes())
                result = sha(b)
            else:
                with Image.open(a) as left:
                    if list(left.size) != item['size']:
                        raise ValueError(f'Unexpected size of {a.name}')
                    out = Image.new('RGBA', left.size)
                    for rect in stripes(left):
                        raw = rgba(left, rect)
                        v = np.frombuffer(fh.read(raw.size), 'u1').reshape(raw.shape)
                        out.paste(Image.fromarray(raw ^ v), rect)
                    out.save(b, compress_level=4)
                    out.close()
                with Image.open(b) as out:
                    result = signature(out)
            if fh.read(1) or result != item['expected']:
                raise ValueError(f'Output integrity failure: {new}')
        print('Verified', new, flush=True)
