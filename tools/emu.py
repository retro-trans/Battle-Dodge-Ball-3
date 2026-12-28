"""Start/stop this project's own headless PPSSPP (no window, no sound; never touches another instance).

  python tools/emu.py start ISO [--ms DIR] | stop
Debugger port: PPSSPP_PORT (default 45800). A second copy: use another port.
"""
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDIR = os.path.join(ROOT, 'work', 'emulator', 'headless')
EXE = os.path.join(EDIR, 'Windows', 'x64', 'Release', 'PPSSPPHeadless.exe')
PORT = os.environ.setdefault('PPSSPP_PORT', '45800')
PIDF = os.path.join(EDIR, 'pid-%s.txt' % PORT)


def alive(pid):
    o = subprocess.run(['tasklist', '/FI', 'PID eq ' + pid, '/FI', 'IMAGENAME eq PPSSPPHeadless.exe', '/NH', '/FO', 'CSV'],
                       capture_output=True, text=True).stdout
    return '"%s"' % pid in o


def stop():
    if not os.path.exists(PIDF):
        return
    pid = open(PIDF).read().strip()
    if alive(pid):
        subprocess.run(['taskkill', '/F', '/PID', pid], capture_output=True)
        for _ in range(50):
            if not alive(pid):
                break
            time.sleep(0.1)
        print('stopped', pid)
    os.remove(PIDF)


def start(iso, ms=None, speed=None):
    stop()
    ms = ms or os.path.join(EDIR, 'ms_' + PORT)
    os.makedirs(ms, exist_ok=True)
    cmd = [EXE, '--graphics=vulkan', '--memstick=' + ms, '--debugger-run=' + PORT, '--realtime',
           '--timeout-wall=7200', '--log', '--loglevel=2']
    if speed:
        cmd.append('--speed=%s' % speed)
    log = open(os.path.join(EDIR, 'log-%s.txt' % PORT), 'wb')
    p = subprocess.Popen(cmd + [os.path.abspath(iso)], creationflags=0x08000208, close_fds=True,
                         stdin=subprocess.DEVNULL, stdout=log, stderr=log)
    open(PIDF, 'w').write(str(p.pid))
    print('pid', p.pid, 'port', PORT)


if __name__ == '__main__':
    if sys.argv[1] == 'stop':
        stop()
    else:
        a = sys.argv[2:]
        start(a[0], a[a.index('--ms') + 1] if '--ms' in a else None, a[a.index('--speed') + 1] if '--speed' in a else None)
