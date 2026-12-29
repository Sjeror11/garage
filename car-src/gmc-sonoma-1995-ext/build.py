"""Build 3D GLB files for the 1995 GMC Sonoma Extended Cab (2WD, 4.3L VIN Z TBI).

Run from the repo root:
    python3 car-src/gmc-sonoma-1995-ext/build.py
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
from sonoma_model import build_truck  # noqa: E402

KEY = 'gmc-sonoma-1995-ext'


def main():
    with tempfile.TemporaryDirectory() as tmp:
        base_glb, body_glb, wiring_glb = build_truck('ext', tmp)
        for name, path in (('base', base_glb), ('body', body_glb), ('wiring', wiring_glb)):
            subprocess.run([sys.executable, os.path.join(ROOT, 'car-src', 'tools', 'finish.py'), path, path], check=True)   # shade and grain
            subprocess.run(['node', os.path.join(ROOT, 'scripts', 'put-model.mjs'), KEY, name, path], check=True)


if __name__ == '__main__':
    main()
