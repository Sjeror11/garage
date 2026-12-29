#!/usr/bin/env python3
"""Last step before put-model.mjs: baked shade in corners and gaps, and grain on cast metal, rubber and plastic. Needs: pip install numpy pillow
The app shows both already (`aoSpec` in js/scene.js). The first car has had them all along.

  finish.py IN.glb OUT.glb [--reach 2] [--dark .8]
      A file compressed with meshopt stays as it is and only gets the shade: grain would unpack it.
      --reach: how far away a surface still gives shade, in app units (1 = 10 cm). --dark: how dark a closed corner gets, 0 to 1.

Shade is worked out on a grid of 1 cm from the file's own parts, so a hood in another file doesn't darken the bay."""
import argparse, io, json, os, re, struct, subprocess, tempfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
KIND = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
TOP = {5120: 127, 5121: 255, 5122: 32767, 5123: 65535}
GRAIN = (('cast', .5, r'iron|cast|rust|^case$|^cover_cast|frame_steel|^pipe$|diff|caliper|bay_cast|^frame$|block'),
         ('fine', .3, r'tire|tyre|rubber|trim|plastic|interior|^seat|undercoat|liner|tank|shroud|bay_grey|^dark$|black|well'))
CELL = .1


def read(path):
    b = open(path, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    return json.loads(b[20:20 + n]), b[28 + n:]


def views(doc, path):
    """The bytes of every buffer view, unpacked if the file is compressed."""
    if 'EXT_meshopt_compression' not in doc.get('extensionsUsed', []):
        blob = read(path)[1]
        return [blob[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']] for v in doc['bufferViews']]
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, 'views')
        subprocess.run(['node', os.path.join(HERE, 'unpack.mjs'), path, out], check=True)
        blob = open(out, 'rb').read()
    parts, at = [], 0
    for v in doc['bufferViews']:
        parts.append(blob[at:at + v['byteLength']])
        at += v['byteLength']
    return parts


def array(doc, data, i):
    a = doc['accessors'][i]
    v, wide, dt = doc['bufferViews'][a['bufferView']], {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']], np.dtype(KIND[a['componentType']])
    step = v.get('byteStride') or dt.itemsize * wide
    out = np.ndarray((a['count'], wide), dt, data[a['bufferView']], a.get('byteOffset', 0), (step, dt.itemsize))
    return np.maximum(out / TOP[a['componentType']], -1.0) if a.get('normalized') else out.astype('f8' if a['componentType'] == 5126 else out.dtype)


def places(doc):
    """[(node matrix, mesh)] of everything in the scene."""
    out = []

    def walk(i, up):
        n = doc['nodes'][i]
        if 'matrix' in n:
            m = np.array(n['matrix'], float).reshape(4, 4).T
        else:
            x, y, z, w = n.get('rotation', (0, 0, 0, 1))
            m = np.eye(4)
            m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(n.get('scale', (1, 1, 1)))
            m[:3, 3] = n.get('translation', (0, 0, 0))
        m = up @ m
        if 'mesh' in n:
            out.append((m, n['mesh']))
        for c in n.get('children', []):
            walk(c, m)
    for i in doc['scenes'][doc.get('scene', 0)]['nodes']:
        walk(i, np.eye(4))
    return out


def solid(tris):
    """Grid of the cells that a surface passes through."""
    rng = np.random.default_rng(1)
    area = np.linalg.norm(np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]), axis=1) / 2
    want = area / (CELL * .5) ** 2
    count = np.floor(want + rng.random(len(want))).astype(int)
    lo = tris.reshape(-1, 3).min(0) - 3
    size = np.ceil((tris.reshape(-1, 3).max(0) + 3 - lo) / CELL).astype(int)
    grid = np.zeros(size, bool)
    ids = np.repeat(np.arange(len(tris)), count)
    for part in np.array_split(ids, max(1, len(ids) // 2000000)):
        u, v = rng.random((2, len(part), 1))
        flip = u + v > 1
        u, v = np.where(flip, 1 - u, u), np.where(flip, 1 - v, v)
        t = tris[part]
        grid[tuple(((t[:, 0] + (t[:, 1] - t[:, 0]) * u + (t[:, 2] - t[:, 0]) * v - lo) / CELL).astype(int).T)] = True
    return grid, lo


def split(P, N, idx):
    """Vertices for a flat projection of each triangle along its main direction: (old vertex numbers, direction of each, new triangles)."""
    way = np.abs(N).argmax(1)[idx]
    face = np.cross(P[idx[:, 1]] - P[idx[:, 0]], P[idx[:, 2]] - P[idx[:, 0]])
    mixed = (way != way[:, :1]).any(1)
    way[mixed] = np.abs(face[mixed]).argmax(1)[:, None]
    pairs, new = np.unique((idx * 3 + way).ravel(), return_inverse=True)
    return pairs // 3, pairs % 3, new.reshape(-1, 3)


def shade(grid, lo, P, N, reach, dark, ways=48):
    k = np.arange(ways) + .5
    up = 1 - 2 * k / ways
    turn = np.pi * (1 + 5 ** .5) * k
    dirs = np.stack([np.cos(turn) * np.sqrt(1 - up * up), up, np.sin(turn) * np.sqrt(1 - up * up)], 1)
    steps = [s for s in (.12, .22, .34, .5, .7, .95, 1.3, 1.7, 2.2, 2.8) if s <= reach]
    hit, total = np.zeros(len(P)), np.zeros(len(P))
    start = P + N * CELL * 1.7
    for d in dirs:
        w = N @ d
        i = np.nonzero(w > .08)[0]
        near = np.zeros(len(i))
        for s in steps[::-1]:
            c = ((start[i] + d * s - lo) / CELL).astype(int)
            np.clip(c, 0, np.array(grid.shape) - 1, out=c)
            near = np.where(grid[c[:, 0], c[:, 1], c[:, 2]], 1 - (s / (reach * 1.15)) ** 1.5, near)
        hit[i] += near * w[i]
        total[i] += w[i]
    return 1 - dark * np.clip(hit / np.maximum(total, 1e-6) * 1.15, 0, 1) ** 1.2


def bumps(kind, size=256):
    """Seamless normal map: `cast` is sand-cast metal, `fine` is molded plastic and rubber."""
    rng = np.random.default_rng(3 if kind == 'cast' else 4)
    f = np.fft.fft2(rng.normal(size=(size, size)))
    q = np.hypot(*np.meshgrid(np.fft.fftfreq(size) * size, np.fft.fftfreq(size) * size))
    mid = (34, 80) if kind == 'cast' else (70, 40)
    h = np.fft.ifft2(f * np.exp(-((q - mid[0]) / mid[1]) ** 2)).real
    h /= h.std()
    n = np.stack([np.roll(h, 1, 1) - np.roll(h, -1, 1), np.roll(h, -1, 0) - np.roll(h, 1, 0), np.full_like(h, 3.2)], 2)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    out = io.BytesIO()
    Image.fromarray(((n * .5 + .5) * 255).round().astype('u1')).save(out, 'JPEG', quality=82, subsampling=0)
    return out.getvalue()


def tidy(doc, blob):
    """Leaves out the data that nothing uses any more."""
    if 'EXT_meshopt_compression' in doc.get('extensionsUsed', []):
        return blob
    prims = [p for m in doc['meshes'] for p in m['primitives']]
    keep = sorted({i for p in prims for i in (*p['attributes'].values(), p['indices'])})
    to = {i: k for k, i in enumerate(keep)}
    for p in {id(p): p for p in prims}.values():
        p['attributes'] = {n: to[i] for n, i in p['attributes'].items()}
        p['indices'] = to[p['indices']]
    doc['accessors'] = [doc['accessors'][i] for i in keep]
    users, out, moved = doc['accessors'] + doc.get('images', []), bytearray(), {}
    for u in users:
        i = u['bufferView']
        if i not in moved:
            v = doc['bufferViews'][i]
            out.extend(bytes(-len(out) % 4))
            moved[i] = len(moved), {**v, 'byteOffset': len(out)}
            out.extend(blob[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']])
        u['bufferView'] = moved[i][0]
    doc['bufferViews'] = [v for _, v in moved.values()]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('src')
    ap.add_argument('out')
    ap.add_argument('--reach', type=float, default=2)
    ap.add_argument('--dark', type=float, default=.8)
    a = ap.parse_args()
    doc, blob = read(a.src)
    if any('COLOR_0' in p['attributes'] for m in doc['meshes'] for p in m['primitives']):
        raise SystemExit(f'STOPPED: {a.src} has its shade already. Start from the file before this step')
    data, blob = views(doc, a.src), bytearray(blob)

    def add(raw, stride=None):
        while len(blob) % 4:
            blob.append(0)
        v = {'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(raw)}
        if stride:
            v.update(byteStride=stride, target=34962)
        blob.extend(raw)
        doc['bufferViews'].append(v)
        return len(doc['bufferViews']) - 1

    seen, items, tris = set(), [], []
    for m, mesh in places(doc):
        for p in doc['meshes'][mesh]['primitives']:
            raw = array(doc, data, p['attributes']['POSITION'])
            P = raw.astype(float) @ m[:3, :3].T + m[:3, 3]
            idx = array(doc, data, p['indices'])[:, 0].astype(int).reshape(-1, 3)
            if doc['materials'][p['material']].get('alphaMode') != 'BLEND':
                tris.append(P[idx])
            if id(p) in seen:                                                   # a mesh used twice keeps the shade of its first place
                continue
            seen.add(id(p))
            N = array(doc, data, p['attributes']['NORMAL']).astype(float) @ np.linalg.inv(m[:3, :3])
            items.append((p, idx, P, N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)))
    grid, lo = solid(np.concatenate(tris))
    points, normals = np.concatenate([i[2] for i in items]), np.concatenate([i[3] for i in items])
    light = shade(grid, lo, points, normals, a.reach, a.dark)
    both = np.concatenate([np.full(len(i[2]), doc['materials'][i[0]['material']].get('doubleSided', False)) for i in items])
    if both.any():                                                              # seen from either side, and some faces point the wrong way: the lighter side counts
        light[both] = np.maximum(light[both], shade(grid, lo, points[both], -normals[both], a.reach, a.dark))

    grain = {}
    for n, mat in enumerate([] if 'EXT_meshopt_compression' in doc.get('extensionsUsed', []) else doc['materials']):
        for kind, scale, names in GRAIN:
            if n not in grain and mat.get('alphaMode') != 'BLEND' and 'normalTexture' not in mat and re.search(names, mat.get('name', '')):
                grain[n] = kind, scale
    maps = {}
    for kind in sorted({g[0] for g in grain.values()}):
        doc.setdefault('images', []).append({'name': kind, 'mimeType': 'image/jpeg', 'bufferView': add(bumps(kind))})
        doc.setdefault('samplers', []).append({'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497})
        doc.setdefault('textures', []).append({'source': len(doc['images']) - 1, 'sampler': len(doc['samplers']) - 1})
        maps[kind] = len(doc['textures']) - 1
    span = 64
    for n, (kind, scale) in grain.items():
        doc['materials'][n]['normalTexture'] = {'index': maps[kind], 'scale': scale, 'extensions': {'KHR_texture_transform': {'scale': [span / (.9 if kind == 'cast' else .6)] * 2}}}

    at = 0
    for p, idx, P, N in items:
        c = np.full((len(P), 4), 255, 'u1')
        c[:, :3] = np.clip(light[at:at + len(P), None] * 255, 0, 255).round()
        at += len(P)
        if p['material'] in grain:
            old, way, new = split(P, N, idx)
            for name in ('POSITION', 'NORMAL'):
                acc = dict(doc['accessors'][p['attributes'][name]])
                view, form = doc['bufferViews'][acc['bufferView']], KIND[acc['componentType']]
                step = view.get('byteStride') or np.dtype(form).itemsize * 3
                rows = np.ndarray((acc['count'], step), 'u1', data[acc['bufferView']][acc.pop('byteOffset', 0):])
                acc.update(bufferView=add(rows[old].tobytes(), step), count=len(old))
                doc['accessors'].append(acc)
                p['attributes'][name] = len(doc['accessors']) - 1
            form, code = ('<u2', 5123) if len(old) < 65536 else ('<u4', 5125)
            doc['accessors'].append({'bufferView': add(new.astype(form).tobytes()), 'componentType': code, 'count': new.size, 'type': 'SCALAR'})
            p['indices'] = len(doc['accessors']) - 1
            c = c[old]
            uv = np.stack([P[old, (way + 1) % 3], P[old, (way + 2) % 3]], 1) / span
            doc['accessors'].append({'bufferView': add((np.clip(uv, -1, 1) * 32767).round().astype('<i2').tobytes(), 4), 'componentType': 5122, 'normalized': True, 'count': len(old), 'type': 'VEC2'})
            p['attributes']['TEXCOORD_0'] = len(doc['accessors']) - 1
        doc['accessors'].append({'bufferView': add(c.tobytes(), 4), 'componentType': 5121, 'normalized': True, 'count': len(c), 'type': 'VEC4'})
        p['attributes']['COLOR_0'] = len(doc['accessors']) - 1
    blob = tidy(doc, blob)
    used = doc.setdefault('extensionsUsed', [])
    used += [e for e in ('KHR_mesh_quantization', 'KHR_texture_transform') if e not in used]
    need = doc.setdefault('extensionsRequired', [])
    need += [e for e in ('KHR_mesh_quantization',) if e not in need]
    while len(blob) % 4:
        blob.append(0)
    doc['buffers'][0]['byteLength'] = len(blob)
    text = json.dumps(doc, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    with open(a.out, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(text) + len(blob)) + struct.pack('<I4s', len(text), b'JSON') + text + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    print(f'{len(light)} points, middle shade {np.median(light):.2f}, darkest {light.min():.2f}, grain on {len(grain)} materials, {len(blob) / 1048576:.1f} MB')


if __name__ == '__main__':
    main()
