"""Make the patch for a build and prove it: patch a clean image, compare hashes.

  python tools/package.py 0.1.0            needs xdelta3 (path in XDELTA3_EXE, or on PATH)
Reads work/output/Battle Dodge Ball 3 (EN vX).iso, writes the .xdelta next to it."""
import hashlib
import os
import shutil
import subprocess
import sys

SRC = 'Battle Dodgeball 3 (Japan) [PSP].iso'
OUT = 'work/output/'


def sha1(p):
    h = hashlib.sha1()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def main(v):
    x = os.environ.get('XDELTA3_EXE') or shutil.which('xdelta3')
    if not x:
        raise SystemExit('xdelta3 not found: set XDELTA3_EXE to its path')
    name = OUT + 'Battle Dodge Ball 3 (EN v%s)' % v
    iso, pat, tmp = name + '.iso', name + '.xdelta', OUT + 'patched.tmp'
    # (xdelta3 itself reads options from a variable named XDELTA: do not use that name)
    # -A: no file names in the patch; window as large as the image because the archive moves
    subprocess.run([x, '-e', '-9', '-f', '-Sdjw', '-A', '-B', '67108864', '-s', SRC, iso, pat], check=True)
    subprocess.run([x, '-d', '-f', '-s', SRC, pat, tmp], check=True)
    a, b = sha1(iso), sha1(tmp)
    os.remove(tmp)
    if a != b:
        raise SystemExit('the patched image differs from the build')
    print('patch', os.path.getsize(pat), 'bytes; patched clean image = build, SHA-1', a)


if __name__ == '__main__':
    main(sys.argv[1])
