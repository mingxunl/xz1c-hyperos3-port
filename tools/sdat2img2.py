import sys, time

TRANS = r"D:\hz\lin\system.transfer.list"
DAT = r"D:\hz\lin\system.new.dat"
OUT = r"D:\hz\lin\system_raw.img"
BS = 4096

def rangeset(src):
    nums = [int(x) for x in src.split(',')]
    if len(nums) != nums[0] + 1:
        raise SystemExit("bad rangeset: " + src)
    return [(nums[i], nums[i + 1]) for i in range(1, len(nums), 2)]

lines = open(TRANS).read().splitlines()
version = int(lines[0])
new_blocks = int(lines[1])
cmds = []
for line in lines[4:]:
    line = line.strip()
    if not line: continue
    parts = line.split(' ')
    cmd = parts[0]
    if cmd in ('erase', 'new', 'zero'):
        cmds.append((cmd, rangeset(parts[1])))

pairs = [p for c in cmds for p in c[1]]
max_size = max(p[1] for p in pairs) * BS
t = time.time()
out = open(OUT, "wb")
out.seek(max_size - 1); out.write(b"\0")
dat = open(DAT, "rb")
written = 0
for cmd, ranges in cmds:
    if cmd != 'new':
        continue
    for begin, end in ranges:
        cnt = end - begin
        out.seek(begin * BS)
        for _ in range(cnt):
            out.write(dat.read(BS))
        written += cnt * BS
out.close()
print("written", written, "dat size", __import__("os").path.getsize(DAT), "cmds", len(cmds), "%.1fs" % (time.time() - t))
