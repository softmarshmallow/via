// CPU preview of a measured grid plus a bounded patch of signed displacement.
#include <algorithm>
#include <cmath>
#include <thread>
#include <vector>

using std::clamp;
using std::max;
using std::min;

static double smooth(double x) {
    x = clamp(x, 0., 1.);
    return x * x * (3 - 2 * x);
}

static double sample(const float *grid, int n, double x, double y) {
    int i = int(x), j = int(y);
    double u = x - i, v = y - j;
    auto p = grid + i + j * n;
    return p[0] * (1 - max(u, v)) + p[n + 1] * min(u, v) +
           (u > v ? p[1] * (u - v) : p[n] * (v - u));
}

extern "C" void view(const float *base, const float *detail, unsigned char *out, int w, int h,
                     int nx, int ny, double ox, double oy, double step, double X, double Y,
                     double Z, double yaw, double down, double fov) {
    const double f = 0.5 * w / tan(fov / 2), a = sin(yaw), b = cos(yaw);
    const double c = cos(down), d = sin(down), sun = tan(16 * acos(-1.) / 180);
    auto ground = [&](double x, double y) {
        return sample(base, 1537, clamp(x / 1.5, 0., 1535.99999), clamp(y / 1.5, 0., 1535.99999));
    };
    auto relief = [&](double x, double y) {
        double u = (x - ox) / step, v = (y - oy) / step;
        double border = min(min(u, v), min(nx - 1 - u, ny - 1 - v));
        if (border <= 0)
            return 0.;
        return sample(detail, nx, u, v) * smooth(border * step / 0.45);
    };
    // Sweep a west-facing horizon once per post for the sun's penumbra.
    std::vector<float> horizon(1537 * 1537);
    for (int j = 0; j < 1537; j++) {
        double top = -1e6;
        int blocker = 0;
        for (int i = 0; i < 1537; i++) {
            int index = j * 1537 + i;
            top -= 1.5 * sun;
            if (top < base[index]) {
                top = base[index];
                blocker = i;
            }
            horizon[index] = (top - base[index]) / (0.7 + 0.045 * (i - blocker));
        }
    }
    const int count = min(16u, max(1u, std::thread::hardware_concurrency()));
    std::vector<std::thread> threads;
    for (int k = 0; k < count; k++)
        threads.emplace_back([&, k] {
            for (int j = k; j < h; j += count)
                for (int i = 0; i < w; i++) {
                    double u = (i + 0.5 - w / 2.) / f, v = (h / 2. - j - 0.5) / f;
                    double rx = a * (c + d * v) + b * u, ry = b * (c + d * v) - a * u,
                           rz = c * v - d;
                    double t = 0, x = 0, y = 0, z = 0;
                    bool hit = false;
                    // The native slopes are grade-limited. Only resolve centimetres
                    // inside the displaced skin, then revert to the coarse field.
                    for (int iter = 0; iter < 12000; iter++) {
                        x = X + t * rx;
                        y = Y + t * ry;
                        z = Z + t * rz;
                        if (x < 0 || x > 2304 || y < 0 || y > 2304 || (z > 104 && rz >= 0))
                            break;
                        double gap = z - ground(x, y);
                        bool near = t < 26 && gap < 0.04;
                        if (near)
                            gap -= relief(x, y) * smooth((26 - t) / 12);
                        if (gap < 0.00004 + t * 0.000015) {
                            hit = true;
                            break;
                        }
                        t += max(near ? 0.001 : max(0.003, t * 0.0008),
                                 (gap - (near || t >= 26 ? 0 : 0.015)) / (1.15 + abs(rz)));
                    }
                    double light = 0;
                    if (hit) {
                        // Interpolate coarse vertex gradients to shade the source mesh.
                        auto slope = [&](int di, int dj) {
                            double p = x / 1.5, q = y / 1.5;
                            int m = int(p), n = int(q);
                            auto grad = [&](int r, int s) {
                                r = clamp(r, 1, 1535);
                                s = clamp(s, 1, 1535);
                                int idx = r + 1537 * s, off = di + 1537 * dj;
                                return (base[idx + off] - base[idx - off]) / 3.;
                            };
                            return (grad(m, n) * (1 - (p - m)) + grad(m + 1, n) * (p - m)) *
                                       (1 - (q - n)) +
                                   (grad(m, n + 1) * (1 - (p - m)) + grad(m + 1, n + 1) * (p - m)) *
                                       (q - n);
                        };
                        double dx = slope(1, 0), dy = slope(0, 1), vis = 1;
                        if (nx && t < 42) {
                            double weight = smooth((42 - t) / 22) * smooth((0.06 - t / f) / 0.043);
                            double e = max(step * 0.65, t / f * 0.55);
                            // The coarse horizon already casts terrain shadows.
                            // Test only excess relief above the smooth local tangent.
                            const double rise = max(0., sun + dx);
                            dx += weight * (relief(x + e, y) - relief(x - e, y)) / (2 * e);
                            dy += weight * (relief(x, y + e) - relief(x, y - e)) / (2 * e);
                            double top = relief(x, y);
                            for (double r = step; r < 0.20; r += step) {
                                double block = relief(x - r, y) - top - r * rise;
                                vis = min(vis, 1 - weight * smooth(block / 0.0015));
                            }
                        }
                        double shadow = sample(horizon.data(), 1537, min(x / 1.5, 1535.99999),
                                               min(y / 1.5, 1535.99999));
                        double norm = sqrt(1 + dx * dx + dy * dy);
                        light =
                            max(0., (dx + sun) / (sqrt(1 + sun * sun) * norm)) * vis *
                                (1 - smooth(shadow)) +
                            .068 * max(0., (.63 + .8 * dy + .53 * dx) / norm) * exp(-.1 * shadow);
                    }
                    double fog = hit ? 1 - exp(-pow(t / 2200, 1.8)) : 1;
                    double sky = clamp(rz * 4, 0., 1.);
                    double rgb[] = {sqrt(42 * 42 + light * 85500), sqrt(15 * 15 + light * 27500),
                                    sqrt(9 * 9 + light * 6200)};
                    double air[] = {220 - 64 * sky, 193 - 16 * sky, 173 + 12 * sky};
                    for (int m = 0; m < 3; m++)
                        out[(j * w + i) * 3 + m] =
                            clamp(rgb[m] * (1 - fog) + air[m] * fog, 0., 255.);
                }
        });
    for (auto &thread : threads)
        thread.join();
}
