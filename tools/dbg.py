"""PPSSPP debugger helpers (module base 0x08804000; addresses below are absolute)."""
import base64
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppsspp_ctl as P

BASE = 0x08804000


class Dbg:
    def __init__(self):
        self.ws = P.connect(10)
        self.ws.s.settimeout(20)

    def call(self, e, **k):
        return self.ws.call(e, **k)

    def read(self, a, n):
        return base64.b64decode(self.call('memory.read', address=a, size=n)['base64'])

    def write(self, a, b):
        return self.call('memory.write', address=a, base64=base64.b64encode(b).decode())

    def regs(self):
        c = self.call('cpu.getAllRegs')['categories'][0]
        return dict(zip(c['registerNames'], c['uintValues']))

    def bp(self, a, on=True):
        if on:
            return self.call('cpu.breakpoint.add', address=a, enabled=True)
        return self.call('cpu.breakpoint.remove', address=a)

    def mbp(self, a, n, read=False, write=False, on=True):
        if on:
            return self.call('memory.breakpoint.add', address=a, size=n, read=read, write=write, enabled=True)
        return self.call('memory.breakpoint.remove', address=a, size=n)

    def resume(self):
        self.ws.send({'event': 'cpu.resume'})

    def halt(self):
        self.ws.send({'event': 'cpu.stepping'})
        P.wait_event(self.ws, 'cpu.stepping')

    def wait(self, t=20):
        self.ws.s.settimeout(t)
        while True:
            r = self.ws.recv()
            if r.get('event') == 'cpu.stepping':
                return r

    def find(self, pat, lo=0x08800000, hi=0x0A000000):
        out = []
        step = 1 << 20
        for a in range(lo, hi, step):
            b = self.read(a, min(step + len(pat), hi - a))
            i = b.find(pat)
            while 0 <= i < step:
                out.append(a + i)
                i = b.find(pat, i + 1)
        return out
