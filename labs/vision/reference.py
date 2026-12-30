"""摘自微孔复判 probe.py。仅保留单条射线取样所需的常量和函数。"""
import statistics

N = 80
GATES = {"minContrast": 48}


def bilinear(image, x, y):
    """Coordinates refer to pixel centers. Sampling is confined to the crop."""
    x0, y0 = int(x), int(y)
    i = y0 * N + x0
    dx, dy = x - x0, y - y0
    upper = image[i] + (image[i + 1] - image[i]) * dx
    lower = image[i + N] + (image[i + N + 1] - image[i + N]) * dx
    return upper + (lower - upper) * dy


def crossing(signal, level, start):
    for i in range(start, len(signal)):
        a, b = signal[i-1], signal[i]
        if a <= level < b:
            return (i - 1 + (level-a)/(b-a)) * 0.5
    return None


def ray_edge(image, x, y, radius, u, v):
    # Sample every half pixel. Read dark and bright shoulders *locally*,
    # so a brightness gradient across the board need not cross 128.
    end = min(1.45 * radius, (x if u < 0 else N-1-x) / max(abs(u), 1e-9) - 0.01,
              (y if v < 0 else N-1-y) / max(abs(v), 1e-9) - 0.01)
    if end < radius + 2:
        return None
    samples = [bilinear(image, x+u*i*0.5, y+v*i*0.5) for i in range(int(end*2) + 1)]
    low = statistics.median(samples[int(1.1*radius):int(1.45*radius)])
    high = statistics.median(samples[-6:])
    if high - low < GATES["minContrast"]:
        return None
    first = crossing(samples, (low+high)*0.5, int(1.25*radius))
    if first is None:
        return None
    # Recenter the shoulders around the coarse crossing. Keep separation
    # symmetric when the crop edge leaves little background on this ray.
    center = int(first*2 + 0.5)
    reach = min(11, len(samples)-1-center, center)
    if reach < 4:
        return None
    low = statistics.median(samples[center-reach:center-reach+3])
    high = statistics.median(samples[center+reach-2:center+reach+1])
    contrast = high-low
    if contrast < GATES["minContrast"]:
        return None
    a, half, b = (crossing(samples, low+f*contrast, center-reach+1)
                  for f in (0.2, 0.5, 0.8))
    if a is None or half is None or b is None or not a < half < b:
        return None
    return x+half*u, y+half*v, b-a
