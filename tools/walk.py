"""Press buttons and make a contact sheet.

  python tools/walk.py out.png "circle 3" "down 1" "~x 0.5" "- 2"
Each step: button (a+b together, "-" = none), then seconds to wait. "~" = no picture for that step.
Buttons may carry a hold time in frames: "right*60 1". A third word also saves that picture as
work/ui/screens/<word>.png: "circle 3 title".
"""
import io
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base64
import ppsspp_ctl as P
from PIL import Image


def grab(ws, tries=6):
    for _ in range(tries):
        ws.send({'event': 'cpu.stepping'})
        P.wait_event(ws, 'cpu.stepping')
        try:
            r = ws.call('gpu.buffer.screenshot', type='uri')
        finally:
            ws.send({'event': 'cpu.resume'})
            P.wait_event(ws, 'cpu.resume')
        if 'uri' in r:
            im = Image.open(io.BytesIO(base64.b64decode(r['uri'].split(',', 1)[1]))).convert('RGB')
            return im.crop((0, 0, 480, 272)) if im.size[0] >= 480 else im
        time.sleep(0.2)
    raise SystemExit('no picture: %s' % r)


def main(out, steps):
    ws = P.connect(15)
    fr = []
    for st in steps:
        b, *w = st.split()
        keep = not b.startswith('~')
        b = b.lstrip('~')
        if b != '-':
            b, _, hold = b.partition('*')
            hold = int(hold or 5)
            for x in b.split('+'):
                ws.call('input.buttons.press', button=x, duration=hold)
            time.sleep(hold / 60)
        time.sleep(float(w[0]) if w else 1)
        if keep:
            fr.append(grab(ws))
            if len(w) > 1:
                os.makedirs('work/ui/screens', exist_ok=True)
                fr[-1].save('work/ui/screens/%s.png' % w[1])
    if fr:
        n = 1 if len(fr) == 1 else 2 if len(fr) <= 4 else 3
        o = Image.new('RGB', (n * 484, -(-len(fr) // n) * 276), (255, 0, 255))
        for i, m in enumerate(fr):
            o.paste(m, (i % n * 484, i // n * 276))
        o.save(out)
    print(len(fr), 'frames')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:])
