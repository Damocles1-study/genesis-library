/* Fixed 80 x 80 gray8 microhole sampler. The caller owns the three doubles.
 * No caching, I/O, allocation, geometry labels or board decisions. */
#include <math.h>
#include <stddef.h>
#include <stdint.h>

enum { SIDE = 80, MAX_SAMPLES = 241 };

static double median(const double *samples, int count) {
    double sorted[MAX_SAMPLES];
    for (int i = 0; i < count; ++i) {
        int j = i;
        while (j > 0 && samples[i] < sorted[j-1]) {
            sorted[j] = sorted[j-1];
            --j;
        }
        sorted[j] = samples[i];
    }
    const int mid = count/2;
    return count % 2 ? sorted[mid] : (sorted[mid-1] + sorted[mid]) * 0.5;
}

static double crossing(const double *signal, int size, double level, int start) {
    for (int i = start; i < size; ++i) {
        const double a = signal[i-1], b = signal[i];
        if (a <= level && level < b)
            return (i - 1 + (level-a)/(b-a)) * 0.5;
    }
    return -1.0;
}

/* 1 = an edge, 0 = no valid edge, -1 = invalid input (no result). */
int qishan_ray(const uint8_t *pixels, size_t bytes, double x, double y,
               double radius, double u, double v, double contrast_min, double *out) {
    if (!pixels || !out || bytes != SIDE*SIDE ||
        !(x >= 0 && x < SIDE-1 && y >= 0 && y < SIDE-1) ||
        !(radius >= 3 && radius <= SIDE && contrast_min > 0 && contrast_min <= 255) ||
        !(fabs(u) <= 1 && fabs(v) <= 1 && fabs(u*u + v*v - 1.0) < 1e-10)) return -1;
    const double dx = (u < 0 ? x : SIDE-1-x)/fmax(fabs(u),1e-9) - 0.01;
    const double dy = (v < 0 ? y : SIDE-1-y)/fmax(fabs(v),1e-9) - 0.01;
    const double end = fmin(1.45*radius,fmin(dx,dy));
    if (end < radius+2) return 0;
    const int count = (int)(end*2)+1;
    const int lo = (int)(1.1*radius), hi = (int)(1.45*radius);
    const int start = (int)(1.25*radius);
    if (count > MAX_SAMPLES || count < 6 || lo >= hi || hi > count || start < 1) return -1;

    double signal[MAX_SAMPLES];
    for (int i = 0; i < count; ++i) {
        const double a = x+u*i*0.5, b = y+v*i*0.5;
        if (!(a >= 0 && b >= 0 && a < SIDE-1 && b < SIDE-1)) return -1;
        const int col = (int)a, row = (int)b;
        const uint8_t *p = pixels + SIDE*row+col;
        const double upper = p[0]+(p[1]-p[0])*(a-col);
        const double lower = p[SIDE]+(p[SIDE+1]-p[SIDE])*(a-col);
        signal[i] = upper + (lower-upper)*(b-row);
    }
    double low = median(signal+lo,hi-lo);
    double high = median(signal+count-6,6);
    if (high-low < contrast_min) return 0;
    const double first = crossing(signal,count,(low+high)*0.5,start);
    if (first < 0) return 0;
    const int center = (int)(first*2+0.5);
    int reach = count-1-center;
    if (reach > 11) reach = 11;
    if (reach > center) reach = center;
    if (reach < 4) return 0;
    low = median(signal+center-reach,3);
    high = median(signal+center+reach-2,3);
    const double contrast = high-low;
    if (contrast < contrast_min) return 0;
    const int from = center-reach+1;
    const double a = crossing(signal,count,low+0.2*contrast,from);
    const double half = crossing(signal,count,low+0.5*contrast,from);
    const double b = crossing(signal,count,low+0.8*contrast,from);
    if (!(a >= 0 && a < half && half < b)) return 0;
    out[0]=x+half*u;
    out[1]=y+half*v;
    out[2]=b-a;
    return 1;
}
