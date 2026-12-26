import subprocess, sys, time, os, ctypes, ctypes.wintypes as wt, struct

u = ctypes.windll.user32
u.SetProcessDPIAware()
OURS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'build', 'Bloody Boy.exe')


def read_counter():
    try:
        d = open(SAV, 'rb').read()
        return struct.unpack_from('<I', d, 0)[0]
    except Exception:
        return -1

def find_win(pid, title_part=None):
    found = []
    @ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
    def cb(h, l):
        if u.IsWindowVisible(h):
            p = wt.DWORD(); u.GetWindowThreadProcessId(h, ctypes.byref(p))
            if p.value == pid:
                buf = ctypes.create_unicode_buffer(256); u.GetWindowTextW(h, buf, 256)
                if title_part is None or title_part in buf.value:
                    found.append(h)
        return True
    u.EnumWindows(cb, 0)
    return found[0] if found else None

def run_ours(T):
    p = subprocess.Popen([OURS, ROM])
    h = None
    for _ in range(100):
        time.sleep(0.05)
        h = find_win(p.pid)
        if h: break
    time.sleep(0.6)
    u.PostMessageW(h, 0x100, 0x20, 0)  # WM_KEYDOWN Space -> hold fast-forward
    t0 = time.time()
    time.sleep(T)
    t1 = time.time()
    u.PostMessageW(h, 0x101, 0x20, 0xC0000001)
    u.PostMessageW(h, 0x0010, 0, 0)
    try:
        p.wait(timeout=8)
    except Exception:
        p.kill()
        print('ours did not exit')
    return t1 - t0

def run_vba(T):
    p = subprocess.Popen([VBA, ROM])
    h = None
    for _ in range(100):
        time.sleep(0.05)
        h = find_win(p.pid)
        if h: break
    u.ShowWindow(h, 9)
    u.SetWindowPos(h, -1, 100, 60, 500, 520, 0x40)
    u.SetForegroundWindow(h)
    u.SetCursorPos(350, 320); u.mouse_event(2, 0, 0, 0, 0); time.sleep(0.05); u.mouse_event(4, 0, 0, 0, 0)
    time.sleep(0.8)
    u.keybd_event(0x20, 0, 0, 0)
    t0 = time.time()
    time.sleep(T)
    t1 = time.time()
    u.keybd_event(0x20, 0, 2, 0)
    time.sleep(0.3)
    u.SetForegroundWindow(h)
    time.sleep(0.2)
    u.keybd_event(0x12, 0, 0, 0)   # Alt down
    u.keybd_event(0x73, 0, 0, 0)   # F4 down
    time.sleep(0.05)
    u.keybd_event(0x73, 0, 2, 0)
    u.keybd_event(0x12, 0, 2, 0)
    try:
        p.wait(timeout=6)
    except Exception:
        u.PostMessageW(h, 0x0010, 0, 0)
        try:
            p.wait(timeout=5)
        except Exception:
            p.kill()
            print('vba did not exit')
    return t1 - t0

if __name__ == '__main__':
    if len(sys.argv) < 4 or sys.argv[1] not in ('ours', 'reference') or (sys.argv[1] == 'reference' and len(sys.argv) != 5):
        sys.exit('Usage: bench_both.py ours|reference seconds cartridge [reference-exe]')
    ROM = os.path.abspath(sys.argv[3])
    SAV = os.path.splitext(ROM)[0] + '.sav'
    which = sys.argv[1]
    T = float(sys.argv[2])
    c0 = read_counter()
    if which == 'ours':
        dt = run_ours(T)
    else:
        VBA = os.path.abspath(sys.argv[4])
        dt = run_vba(T)
    c1 = read_counter()
    print('%s T=%.2f wall=%.2f counter %d -> %d delta=%d fps=%.1f' % (which, T, dt, c0, c1, c1 - c0, (c1 - c0) / dt))
