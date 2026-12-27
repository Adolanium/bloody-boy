import subprocess, sys, time, os
from PIL import Image
# usage: multishot.py cartridge name frames spec... --shot N [--shot N ...] [--save-in path] [--save-out path]
cartridge, name, n = sys.argv[1:4]
rest = sys.argv[4:]
specs = []
shots = []
save_in = None
save_out = None
i = 0
while i < len(rest):
    a = rest[i]
    if a == '--shot':
        shots.append(int(rest[i + 1])); i += 2
    elif a == '--save-in':
        save_in = rest[i + 1]; i += 2
    elif a == '--save-out':
        save_out = rest[i + 1]; i += 2
    else:
        specs.append(a); i += 1
keys = []
for s in specs:
    parts = s.split(':')
    if parts[0] == 'auto':
        start, end, step, mask, dur = map(int, parts[1:6])
        if step <= 0: sys.exit("Auto input step must be positive.")
        f = start
        while f < end:
            keys.append((f, mask, dur)); f += step
    else:
        keys.append((int(parts[0]), int(parts[1]), int(parts[2])))
exe = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'build', 'bba_rel.exe')
if not name or not all(c.isalnum() or c in '-_' for c in name):
    sys.exit('Use a simple output name without directories.')
folder = os.path.join(os.path.dirname(os.path.dirname(exe)), 'analysis')
os.makedirs(folder, exist_ok=True)
base = os.path.join(folder, name)
for shot in shots:
    for ext in ('ppm', 'png'):
        path = f'{base}_{shot}.{ext}'
        if os.path.isfile(path):
            os.remove(path)
cmd = [exe, '--headless', cartridge, n, '--ppm', base]
for (f, m, d) in keys:
    cmd += ['--key', str(f), str(m), str(d)]
for s in shots:
    cmd += ['--shot', str(s)]
if save_in: cmd += ['--save-in', save_in]
if save_out: cmd += ['--save-out', save_out]
t0 = time.time()
with open(base + '.txt', 'w') as f:
    r = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT)
dt = time.time() - t0
outs = []
for s in shots:
    ppm = '%s_%d.ppm' % (base, s)
    png = '%s_%d.png' % (base, s)
    if os.path.exists(ppm):
        im = Image.open(ppm)
        im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(png)
        outs.append(png)
    else:
        outs.append('MISSING ' + ppm)
print(name, 'rc', r.returncode, 'time %.1fs' % dt, 'keys', len(keys), 'shots', len(shots))
for o in outs: print(' ', o)
print(open(base + '.txt').read()[:400])

if r.returncode or any(o.startswith("MISSING ") for o in outs):
    sys.exit(1)
