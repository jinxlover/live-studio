"""Does rate() find a speed that is known? Readings every 5 minutes, rounded down to whole percents."""
import sys, random; sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else '..')
import importlib; rate = importlib.import_module(sys.argv[2] if len(sys.argv) > 2 else 'usage').rate
def past(v, minutes, start=40.3, gap=5): return [[i * gap * 60, int(start + v * i * gap / 60)] for i in range(minutes // gap + 1)]
for v in (.5, 1, 2, 4, 9):
    for m in (30, 60, 180, 360):
        got = [rate(past(v, m, 40 + random.random()), 0) for _ in range(200)]; h = [g['hour'] for g in got if 'hour' in g]
        print(f'true {v}%/h after {m:3} min:', f'{min(h):.2f} to {max(h):.2f}, average {sum(h)/len(h):.2f}' if h else got[0])
p = past(4, 120); print('stopped 2 h ago:', rate(p + [[7200 + i * 300, p[-1][1]] for i in range(1, 25)], 0), '\nhall was closed:', rate([[a - 9000, b - 5] for a, b in past(4, 120)][:-9] + past(4, 20, 60), 0), '\nnothing yet:', rate([], 0), '\nidle:', rate(past(0, 90), 0))
