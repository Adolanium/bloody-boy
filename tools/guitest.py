import subprocess, sys, time, os, ctypes, ctypes.wintypes as wt
from pathlib import Path
from PIL import ImageGrab

user32 = ctypes.windll.user32
user32.SetProcessDPIAware()

exe = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'build', 'Bloody Boy.exe')
proc = None
hwnd = None

def find_window(pid):
    found = []
    @ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
    def cb(h, l):
        p = wt.DWORD()
        user32.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == pid and user32.IsWindowVisible(h):
            found.append(h)
        return True
    user32.EnumWindows(cb, 0)
    return found[0] if found else None

def title():
    buf = ctypes.create_unicode_buffer(512)
    user32.GetWindowTextW(hwnd, buf, 512)
    return buf.value

def shot(name):
    r = wt.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    img = ImageGrab.grab(bbox=(r.left, r.top, r.right, r.bottom))
    if not name or not all(c.isalnum() or c in '-_' for c in name):
        sys.exit('Use a simple output name without directories.')
    folder = Path(__file__).resolve().parents[1] / 'analysis'
    folder.mkdir(exist_ok=True)
    out = folder / (name + '.png')
    img.save(out)
    print('shot', out, img.size)

def key(vk, ms=60):
    user32.PostMessageW(hwnd, 0x100, vk, 0)
    time.sleep(ms / 1000.0)
    user32.PostMessageW(hwnd, 0x101, vk, 0xC0000001)

def hold(vk):
    user32.PostMessageW(hwnd, 0x100, vk, 0)

def release(vk):
    user32.PostMessageW(hwnd, 0x101, vk, 0xC0000001)

def resize(w, h):
    user32.SetWindowPos(hwnd, 0, 100, 100, w, h, 0x0004 | 0x0040)

def start(args):
    global proc, hwnd
    cmd = [exe] + args
    proc = subprocess.Popen(cmd)
    for _ in range(100):
        time.sleep(0.1)
        hwnd = find_window(proc.pid)
        if hwnd: break
    print('pid', proc.pid, 'hwnd', hwnd)

steps = sys.argv[1:]
for st in steps:
    p = st.split(':', 1)
    op = p[0]
    arg = p[1] if len(p) > 1 else ''
    if op == 'launch':
        start([arg] if arg else [])
    elif op == 'wait':
        time.sleep(int(arg) / 1000.0)
    elif op == 'title':
        print('TITLE:', title())
    elif op == 'shot':
        shot(arg)
    elif op == 'key':
        parts = arg.split(':')
        key(int(parts[0], 16), int(parts[1]) if len(parts) > 1 else 60)
    elif op == 'tap':
        parts = arg.split(':')
        vk = int(parts[0], 16); interval = int(parts[1]); count = int(parts[2]); dur = int(parts[3]) if len(parts) > 3 else 25
        for _ in range(count):
            key(vk, dur)
            time.sleep(max(0, interval - dur) / 1000.0)
    elif op == 'hold':
        hold(int(arg, 16))
    elif op == 'release':
        release(int(arg, 16))
    elif op == 'resize':
        parts = arg.split(',')
        resize(int(parts[0]), int(parts[1]))
    elif op == 'close':
        user32.PostMessageW(hwnd, 0x0010, 0, 0)
    elif op == 'waitclose':
        try:
            proc.wait(timeout=5)
            print('exited rc', proc.returncode)
        except Exception as e:
            print('did not exit', e)
            proc.kill()
    elif op == 'kill':
        proc.kill()
