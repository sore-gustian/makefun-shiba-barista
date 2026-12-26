#!/usr/bin/env python3
"""Generate a 1024x1024 flat-illustration PNG of a focused Shiba Inu barista
pouring rosetta heart latte art into a ceramic cup.

Uses only the Python standard library. Output is deterministic.
"""

import math
import os
import random
import struct
import zlib

WIDTH = 1024
HEIGHT = 1024


def clamp(v, lo=0.0, hi=1.0):
    if v < lo:
        return lo
    if v > hi:
        return hi
    return v


def clamp_i(v, lo=0, hi=255):
    if v < lo:
        return lo
    if v > hi:
        return hi
    return int(v)


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_color(c1, c2, t):
    return (
        c1[0] + (c2[0] - c1[0]) * t,
        c1[1] + (c2[1] - c1[1]) * t,
        c1[2] + (c2[2] - c1[2]) * t,
    )


class Canvas:
    """Simple RGB bytearray canvas with alpha-blended shape primitives."""

    def __init__(self, width, height, bg=(46, 26, 18)):
        self.w = width
        self.h = height
        self.buf = bytearray(bytes(bg) * (width * height))

    def blend_px(self, x, y, color, alpha=1.0):
        if x < 0 or y < 0 or x >= self.w or y >= self.h or alpha <= 0.0:
            return
        idx = (y * self.w + x) * 3
        if alpha >= 0.999:
            self.buf[idx] = clamp_i(color[0])
            self.buf[idx + 1] = clamp_i(color[1])
            self.buf[idx + 2] = clamp_i(color[2])
            return
        inv = 1.0 - alpha
        self.buf[idx] = clamp_i(self.buf[idx] * inv + color[0] * alpha)
        self.buf[idx + 1] = clamp_i(self.buf[idx + 1] * inv + color[1] * alpha)
        self.buf[idx + 2] = clamp_i(self.buf[idx + 2] * inv + color[2] * alpha)

    def add_px(self, x, y, color, strength=1.0):
        if x < 0 or y < 0 or x >= self.w or y >= self.h or strength <= 0.0:
            return
        idx = (y * self.w + x) * 3
        self.buf[idx] = clamp_i(self.buf[idx] + color[0] * strength)
        self.buf[idx + 1] = clamp_i(self.buf[idx + 1] + color[1] * strength)
        self.buf[idx + 2] = clamp_i(self.buf[idx + 2] + color[2] * strength)

    def fill_linear_grad_rect(self, x0, y0, x1, y1, c_top, c_bot, alpha=1.0):
        ix0 = max(0, int(math.floor(x0)))
        iy0 = max(0, int(math.floor(y0)))
        ix1 = min(self.w - 1, int(math.ceil(x1)))
        iy1 = min(self.h - 1, int(math.ceil(y1)))
        span = max(1.0, float(y1 - y0))
        inv = 1.0 - alpha
        w3 = self.w * 3
        buf = self.buf
        for y in range(iy0, iy1 + 1):
            t = clamp((y - y0) / span)
            cr = c_top[0] + (c_bot[0] - c_top[0]) * t
            cg = c_top[1] + (c_bot[1] - c_top[1]) * t
            cb = c_top[2] + (c_bot[2] - c_top[2]) * t
            row = y * w3
            if alpha >= 0.999:
                ir = clamp_i(cr)
                ig = clamp_i(cg)
                ib = clamp_i(cb)
                for x in range(ix0, ix1 + 1):
                    idx = row + x * 3
                    buf[idx] = ir
                    buf[idx + 1] = ig
                    buf[idx + 2] = ib
            else:
                ar = cr * alpha
                ag = cg * alpha
                ab = cb * alpha
                for x in range(ix0, ix1 + 1):
                    idx = row + x * 3
                    buf[idx] = clamp_i(buf[idx] * inv + ar)
                    buf[idx + 1] = clamp_i(buf[idx + 1] * inv + ag)
                    buf[idx + 2] = clamp_i(buf[idx + 2] * inv + ab)

    def fill_rect(self, x0, y0, x1, y1, color, alpha=1.0):
        self.fill_linear_grad_rect(x0, y0, x1, y1, color, color, alpha)

    def fill_rounded_rect(self, x0, y0, x1, y1, r, color, alpha=1.0, aa=1.2):
        r = max(0.0, min(r, (x1 - x0) * 0.5, (y1 - y0) * 0.5))
        ix0 = max(0, int(math.floor(x0 - aa)))
        iy0 = max(0, int(math.floor(y0 - aa)))
        ix1 = min(self.w - 1, int(math.ceil(x1 + aa)))
        iy1 = min(self.h - 1, int(math.ceil(y1 + aa)))
        cx = (x0 + x1) * 0.5
        cy = (y0 + y1) * 0.5
        hx = (x1 - x0) * 0.5 - r
        hy = (y1 - y0) * 0.5 - r
        buf = self.buf
        w3 = self.w * 3
        cr, cg, cb = color
        for y in range(iy0, iy1 + 1):
            dy = abs(y - cy) - hy
            qy = dy if dy > 0.0 else 0.0
            row = y * w3
            for x in range(ix0, ix1 + 1):
                dx = abs(x - cx) - hx
                qx = dx if dx > 0.0 else 0.0
                dist = math.hypot(qx, qy) + min(max(dx, dy), 0.0) - r
                if dist <= -aa:
                    a = alpha
                elif dist >= aa:
                    continue
                else:
                    a = alpha * (0.5 - dist / (2.0 * aa))
                if a >= 0.999:
                    idx = row + x * 3
                    buf[idx] = clamp_i(cr)
                    buf[idx + 1] = clamp_i(cg)
                    buf[idx + 2] = clamp_i(cb)
                elif a > 0.0:
                    inv = 1.0 - a
                    idx = row + x * 3
                    buf[idx] = clamp_i(buf[idx] * inv + cr * a)
                    buf[idx + 1] = clamp_i(buf[idx + 1] * inv + cg * a)
                    buf[idx + 2] = clamp_i(buf[idx + 2] * inv + cb * a)

    def fill_circle(self, cx, cy, r, color, alpha=1.0, aa=1.2):
        self.fill_ellipse(cx, cy, r, r, color, alpha=alpha, aa=aa)

    def fill_ellipse(self, cx, cy, rx, ry, color, alpha=1.0, angle=0.0, aa=1.2):
        if rx <= 0.5 or ry <= 0.5:
            return
        cos_a = math.cos(-angle)
        sin_a = math.sin(-angle)
        bound_x = math.hypot(rx * cos_a, ry * sin_a) + aa + 1.0
        bound_y = math.hypot(rx * sin_a, ry * cos_a) + aa + 1.0
        ix0 = max(0, int(math.floor(cx - bound_x)))
        iy0 = max(0, int(math.floor(cy - bound_y)))
        ix1 = min(self.w - 1, int(math.ceil(cx + bound_x)))
        iy1 = min(self.h - 1, int(math.ceil(cy + bound_y)))
        inv_rx = 1.0 / rx
        inv_ry = 1.0 / ry
        avg_r = min(rx, ry)
        feather = aa / max(1.0, avg_r)
        cr, cg, cb = color
        buf = self.buf
        w3 = self.w * 3
        for y in range(iy0, iy1 + 1):
            dy = y - cy
            row = y * w3
            for x in range(ix0, ix1 + 1):
                dx = x - cx
                if angle != 0.0:
                    lx = dx * cos_a - dy * sin_a
                    ly = dx * sin_a + dy * cos_a
                else:
                    lx = dx
                    ly = dy
                nx = lx * inv_rx
                ny = ly * inv_ry
                d = math.sqrt(nx * nx + ny * ny)
                if d >= 1.0 + feather:
                    continue
                if d <= 1.0 - feather:
                    a = alpha
                else:
                    a = alpha * (1.0 + feather - d) / (2.0 * feather)
                if a >= 0.999:
                    idx = row + x * 3
                    buf[idx] = clamp_i(cr)
                    buf[idx + 1] = clamp_i(cg)
                    buf[idx + 2] = clamp_i(cb)
                elif a > 0.0:
                    inv = 1.0 - a
                    idx = row + x * 3
                    buf[idx] = clamp_i(buf[idx] * inv + cr * a)
                    buf[idx + 1] = clamp_i(buf[idx + 1] * inv + cg * a)
                    buf[idx + 2] = clamp_i(buf[idx + 2] * inv + cb * a)

    def stroke_ellipse(self, cx, cy, rx, ry, thickness, color, alpha=1.0, angle=0.0):
        steps = max(48, int(max(rx, ry) * 2.2))
        pts = []
        cos_a = math.cos(angle)
        sin_a = math.sin(angle)
        for i in range(steps + 1):
            t = 2.0 * math.pi * i / steps
            lx = rx * math.cos(t)
            ly = ry * math.sin(t)
            pts.append((cx + lx * cos_a - ly * sin_a, cy + lx * sin_a + ly * cos_a))
        for i in range(steps):
            self.draw_capsule(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], thickness * 0.5, color, alpha)

    def fill_radial_glow(self, cx, cy, r, color, alpha=0.5, power=1.8, additive=False):
        if r <= 1.0:
            return
        ix0 = max(0, int(math.floor(cx - r)))
        iy0 = max(0, int(math.floor(cy - r)))
        ix1 = min(self.w - 1, int(math.ceil(cx + r)))
        iy1 = min(self.h - 1, int(math.ceil(cy + r)))
        inv_r = 1.0 / r
        cr, cg, cb = color
        buf = self.buf
        w3 = self.w * 3
        for y in range(iy0, iy1 + 1):
            dy = (y - cy) * inv_r
            dy2 = dy * dy
            row = y * w3
            for x in range(ix0, ix1 + 1):
                dx = (x - cx) * inv_r
                d2 = dx * dx + dy2
                if d2 >= 1.0:
                    continue
                t = (1.0 - math.sqrt(d2)) ** power
                a = alpha * t
                idx = row + x * 3
                if additive:
                    buf[idx] = clamp_i(buf[idx] + cr * a)
                    buf[idx + 1] = clamp_i(buf[idx + 1] + cg * a)
                    buf[idx + 2] = clamp_i(buf[idx + 2] + cb * a)
                else:
                    inv = 1.0 - a
                    buf[idx] = clamp_i(buf[idx] * inv + cr * a)
                    buf[idx + 1] = clamp_i(buf[idx + 1] * inv + cg * a)
                    buf[idx + 2] = clamp_i(buf[idx + 2] * inv + cb * a)

    def fill_polygon(self, points, color, alpha=1.0):
        if len(points) < 3:
            return
        min_y = max(0, int(math.floor(min(p[1] for p in points))))
        max_y = min(self.h - 1, int(math.ceil(max(p[1] for p in points))))
        n = len(points)
        cr, cg, cb = color
        inv = 1.0 - alpha
        buf = self.buf
        w3 = self.w * 3
        for y in range(min_y, max_y + 1):
            sy = y + 0.5
            xs = []
            j = n - 1
            for i in range(n):
                xi, yi = points[i]
                xj, yj = points[j]
                if (yi < sy <= yj) or (yj < sy <= yi):
                    xs.append(xi + (sy - yi) * (xj - xi) / (yj - yi))
                j = i
            xs.sort()
            row = y * w3
            for k in range(0, len(xs) - 1, 2):
                x0 = max(0, int(math.floor(xs[k])))
                x1 = min(self.w - 1, int(math.ceil(xs[k + 1])))
                if alpha >= 0.999:
                    ir = clamp_i(cr)
                    ig = clamp_i(cg)
                    ib = clamp_i(cb)
                    for x in range(x0, x1 + 1):
                        idx = row + x * 3
                        buf[idx] = ir
                        buf[idx + 1] = ig
                        buf[idx + 2] = ib
                else:
                    ar = cr * alpha
                    ag = cg * alpha
                    ab = cb * alpha
                    for x in range(x0, x1 + 1):
                        idx = row + x * 3
                        buf[idx] = clamp_i(buf[idx] * inv + ar)
                        buf[idx + 1] = clamp_i(buf[idx + 1] * inv + ag)
                        buf[idx + 2] = clamp_i(buf[idx + 2] * inv + ab)

    def draw_capsule(self, x0, y0, x1, y1, radius, color, alpha=1.0, aa=1.1):
        ix0 = max(0, int(math.floor(min(x0, x1) - radius - aa)))
        iy0 = max(0, int(math.floor(min(y0, y1) - radius - aa)))
        ix1 = min(self.w - 1, int(math.ceil(max(x0, x1) + radius + aa)))
        iy1 = min(self.h - 1, int(math.ceil(max(y0, y1) + radius + aa)))
        dx = x1 - x0
        dy = y1 - y0
        len_sq = dx * dx + dy * dy
        cr, cg, cb = color
        buf = self.buf
        w3 = self.w * 3
        for y in range(iy0, iy1 + 1):
            row = y * w3
            py = y - y0
            for x in range(ix0, ix1 + 1):
                px = x - x0
                if len_sq > 1e-6:
                    t = (px * dx + py * dy) / len_sq
                    if t < 0.0:
                        t = 0.0
                    elif t > 1.0:
                        t = 1.0
                else:
                    t = 0.0
                cx = px - t * dx
                cy = py - t * dy
                dist = math.hypot(cx, cy) - radius
                if dist >= aa:
                    continue
                if dist <= -aa:
                    a = alpha
                else:
                    a = alpha * (0.5 - dist / (2.0 * aa))
                if a >= 0.999:
                    idx = row + x * 3
                    buf[idx] = clamp_i(cr)
                    buf[idx + 1] = clamp_i(cg)
                    buf[idx + 2] = clamp_i(cb)
                elif a > 0.0:
                    inv = 1.0 - a
                    idx = row + x * 3
                    buf[idx] = clamp_i(buf[idx] * inv + cr * a)
                    buf[idx + 1] = clamp_i(buf[idx + 1] * inv + cg * a)
                    buf[idx + 2] = clamp_i(buf[idx + 2] * inv + cb * a)

    def draw_quad_bezier(self, p0, p1, p2, r0, r2, color, alpha=1.0, steps=28):
        prev = p0
        for i in range(1, steps + 1):
            t = i / steps
            mt = 1.0 - t
            x = mt * mt * p0[0] + 2.0 * mt * t * p1[0] + t * t * p2[0]
            y = mt * mt * p0[1] + 2.0 * mt * t * p1[1] + t * t * p2[1]
            r = lerp(r0, r2, t)
            self.draw_capsule(prev[0], prev[1], x, y, r, color, alpha)
            prev = (x, y)

    def draw_cubic_bezier(self, p0, p1, p2, p3, r_func, color, alpha=1.0, steps=42):
        prev = p0
        for i in range(1, steps + 1):
            t = i / steps
            mt = 1.0 - t
            x = (
                mt * mt * mt * p0[0]
                + 3.0 * mt * mt * t * p1[0]
                + 3.0 * mt * t * t * p2[0]
                + t * t * t * p3[0]
            )
            y = (
                mt * mt * mt * p0[1]
                + 3.0 * mt * mt * t * p1[1]
                + 3.0 * mt * t * t * p2[1]
                + t * t * t * p3[1]
            )
            r = r_func(t)
            self.draw_capsule(prev[0], prev[1], x, y, r, color, alpha)
            prev = (x, y)

    def apply_vignette(self, strength=0.34):
        """Warm dark espresso vignette framing the focal pour triangle."""
        buf = self.buf
        w = self.w
        h = self.h
        cx = w * 0.5
        cy = h * 0.48
        max_d2 = cx * cx + cy * cy
        w3 = w * 3
        for y in range(h):
            dy = y - cy
            dy2 = dy * dy
            row = y * w3
            for x in range(w):
                dx = x - cx
                r2 = (dx * dx + dy2) / max_d2
                if r2 <= 0.22:
                    continue
                t = (r2 - 0.22) / 0.78
                dark = 1.0 - strength * (t * t)
                idx = row + x * 3
                buf[idx] = clamp_i(buf[idx] * dark)
                buf[idx + 1] = clamp_i(buf[idx + 1] * dark)
                buf[idx + 2] = clamp_i(buf[idx + 2] * dark)

    def apply_speckle_grain(self, seed=42, strength=2, chroma=0):
        """Add subtle deterministic warm illustration grain / paper texture.

        Uses sparse multi-scale speckle + light luminance jitter so the
        illustration feels tactile without repeating patterns or bloating PNG size.
        """
        rng = random.Random(seed)
        buf = self.buf
        w = self.w
        h = self.h
        w3 = w * 3
        if strength > 0:
            # Subtle per-pixel luminance jitter (~1-2 levels) on a subset of pixels
            # gives crisp matte-paper feel while compressing cleanly into 300-600 KB.
            for y in range(h):
                row = y * w3
                for x in range(w):
                    if rng.random() < 0.10:
                        g = rng.randint(-strength, strength)
                        idx = row + x * 3
                        r = buf[idx] + g
                        gr = buf[idx + 1] + g
                        b = buf[idx + 2] + g
                        buf[idx] = 0 if r < 0 else (255 if r > 255 else r)
                        buf[idx + 1] = 0 if gr < 0 else (255 if gr > 255 else gr)
                        buf[idx + 2] = 0 if b < 0 else (255 if b > 255 else b)
        # Warm floating cafe dust speckles / organic paper flecks
        for _ in range(900):
            sx = rng.randrange(w)
            sy = rng.randrange(h)
            rad = rng.uniform(0.7, 1.8)
            warm = (255, 228, 178) if rng.random() < 0.55 else (38, 20, 12)
            a = rng.uniform(0.05, 0.14)
            self.fill_circle(sx, sy, rad, warm, alpha=a, aa=0.9)


def write_png(path, width, height, rgb_bytes):
    def chunk(tag, data):
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)  # Filter type 0 (None)
        row_start = y * stride
        raw.extend(rgb_bytes[row_start : row_start + stride])

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw), level=9)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


def draw_heart(c, cx, cy, size, color, alpha=1.0, tilt=0.0):
    """Draw a smooth plump heart using two circles + triangle + polygon refinement."""
    pts = []
    cos_t = math.cos(tilt)
    sin_t = math.sin(tilt)
    steps = 48
    for i in range(steps):
        t = 2.0 * math.pi * i / steps
        hx = 16.0 * (math.sin(t) ** 3)
        hy = -(
            13.0 * math.cos(t)
            - 5.0 * math.cos(2.0 * t)
            - 2.0 * math.cos(3.0 * t)
            - math.cos(4.0 * t)
        )
        sx = hx * (size / 16.0)
        sy = hy * (size / 16.0)
        pts.append((cx + sx * cos_t - sy * sin_t, cy + sx * sin_t + sy * cos_t))
    c.fill_polygon(pts, color, alpha=alpha)


def draw_background(c):
    # Warm espresso-to-amber cafe wall
    c.fill_linear_grad_rect(0, 0, WIDTH, 730, (44, 23, 15), (122, 64, 30))

    # Big warm radial glow behind the Shiba barista
    c.fill_radial_glow(450, 390, 560, (238, 152, 68), alpha=0.45, power=1.7)
    c.fill_radial_glow(590, 620, 380, (255, 198, 110), alpha=0.22, power=2.0)

    # Lower wall wainscoting panel behind counter
    c.fill_linear_grad_rect(0, 540, WIDTH, 735, (62, 33, 21), (36, 18, 11))
    for x in range(0, WIDTH, 64):
        c.fill_rect(x, 540, x + 5, 735, (28, 14, 8), alpha=0.45)
        c.fill_rect(x + 6, 540, x + 9, 735, (112, 66, 36), alpha=0.16)
    c.fill_rect(0, 534, WIDTH, 548, (96, 54, 28), alpha=0.95)
    c.fill_rect(0, 534, WIDTH, 538, (165, 102, 54), alpha=0.45)

    # Arched sunlit window on the left wall
    win_l, win_r, win_t, win_b = 34, 232, 82, 512
    c.fill_rounded_rect(win_l - 14, win_t - 14, win_r + 14, win_b + 12, 92, (48, 25, 16), alpha=0.95)
    c.fill_rounded_rect(win_l, win_t, win_r, win_b, 80, (255, 224, 154), alpha=0.92)
    c.fill_linear_grad_rect(win_l + 6, win_t + 160, win_r - 6, win_b - 6, (255, 210, 130), (242, 164, 88), alpha=0.75)
    # Soft sunlit morning hills / sky glow inside window
    c.fill_circle(135, 215, 72, (255, 248, 214), alpha=0.68)
    c.fill_ellipse(115, 445, 130, 88, (186, 118, 62), alpha=0.42)
    c.fill_ellipse(195, 470, 95, 70, (148, 86, 44), alpha=0.48)
    # Window mullions
    c.fill_rect(128, win_t, 140, win_b, (56, 29, 18), alpha=0.95)
    c.fill_rect(win_l, 292, win_r, 304, (56, 29, 18), alpha=0.95)
    c.fill_rect(win_l, 405, win_r, 415, (56, 29, 18), alpha=0.95)
    # Window sill
    c.fill_rounded_rect(win_l - 22, win_b - 4, win_r + 22, win_b + 20, 6, (78, 42, 23), alpha=1.0)
    c.fill_rect(win_l - 18, win_b - 4, win_r + 18, win_b + 1, (194, 128, 68), alpha=0.45)

    # Diagonal golden morning sunbeam
    c.fill_polygon(
        [(135, 150), (235, 210), (740, 740), (350, 740)],
        (255, 224, 152),
        alpha=0.075,
    )
    c.fill_polygon(
        [(70, 310), (225, 310), (540, 740), (140, 740)],
        (255, 216, 138),
        alpha=0.055,
    )

    # Wooden back shelf on the right side
    sx0, sx1, sy = 670, 995, 344
    c.fill_rect(sx0 + 18, sy + 16, sx0 + 36, sy + 48, (32, 16, 10), alpha=0.9)
    c.fill_rect(sx1 - 56, sy + 16, sx1 - 38, sy + 48, (32, 16, 10), alpha=0.9)
    c.fill_rounded_rect(sx0, sy, sx1, sy + 18, 4, (112, 62, 32), alpha=1.0)
    c.fill_rect(sx0 + 2, sy, sx1 - 2, sy + 4, (186, 118, 64), alpha=0.45)

    # Minimalist coffee bag & jar silhouettes on shelf (no text)
    c.fill_rounded_rect(704, 248, 762, 344, 8, (182, 74, 48), alpha=0.95)
    c.fill_rect(704, 260, 762, 272, (132, 46, 28), alpha=0.9)
    c.fill_circle(733, 304, 12, (242, 218, 174), alpha=0.88)

    # Small ceramic mug stack on shelf
    c.fill_rounded_rect(786, 302, 828, 344, 7, (238, 224, 198), alpha=0.95)
    c.fill_rounded_rect(786, 262, 828, 302, 7, (38, 92, 86), alpha=0.95)
    c.stroke_ellipse(830, 322, 10, 11, 5, (238, 224, 198), alpha=0.9)
    c.stroke_ellipse(830, 282, 10, 11, 5, (38, 92, 86), alpha=0.9)

    # Glass jar of coffee beans
    c.fill_rounded_rect(858, 276, 906, 344, 10, (198, 152, 104), alpha=0.48)
    c.fill_rounded_rect(862, 294, 902, 340, 8, (66, 34, 18), alpha=0.92)
    c.fill_rounded_rect(856, 268, 908, 280, 4, (134, 82, 44), alpha=0.95)
    c.fill_rect(868, 284, 874, 332, (255, 240, 210), alpha=0.35)

    # Cozy potted trailing plant on right edge of shelf
    c.fill_polygon([(924, 296), (976, 296), (968, 344), (932, 344)], (178, 86, 52), alpha=1.0)
    c.fill_rounded_rect(920, 288, 980, 302, 4, (196, 100, 62), alpha=1.0)
    leaf_clusters = [
        (934, 276, 20, 11, -0.5, (52, 108, 66)),
        (954, 266, 22, 12, 0.3, (64, 126, 76)),
        (970, 278, 20, 11, 0.65, (44, 92, 56)),
        (944, 282, 18, 10, -0.15, (74, 142, 84)),
        (962, 292, 16, 10, 1.1, (54, 112, 68)),
        (974, 314, 15, 9, 1.35, (64, 126, 76)),
        (984, 336, 14, 8, 1.2, (48, 98, 60)),
        (990, 360, 12, 8, 1.4, (64, 126, 76)),
    ]
    for lx, ly, rx, ry, ang, col in leaf_clusters:
        c.fill_ellipse(lx, ly, rx, ry, col, alpha=0.96, angle=ang)

    # Soft golden bokeh lights in background
    bokeh = [
        (292, 140, 28, (255, 224, 138), 0.20),
        (680, 170, 36, (255, 198, 112), 0.16),
        (780, 440, 44, (255, 204, 118), 0.14),
        (895, 505, 30, (255, 228, 152), 0.16),
        (260, 470, 34, (255, 212, 126), 0.14),
        (648, 405, 22, (255, 232, 162), 0.16),
        (92, 620, 38, (255, 186, 98), 0.10),
    ]
    for bx, by, br, bc, ba in bokeh:
        c.fill_circle(bx, by, br, bc, alpha=ba, aa=6.0)

    # Two warm hanging brass pendant lamps (clear of the Shiba's ears)
    for lx, cord_bottom in ((204, 82), (812, 138)):
        c.fill_rect(lx - 2, 0, lx + 2, cord_bottom - 18, (28, 15, 10), alpha=0.95)
        # Light cone downward
        c.fill_polygon(
            [(lx - 28, cord_bottom + 14), (lx + 28, cord_bottom + 14), (lx + 150, cord_bottom + 240), (lx - 150, cord_bottom + 240)],
            (255, 222, 142),
            alpha=0.075,
        )
        # Glowing bulb
        c.fill_radial_glow(lx, cord_bottom + 22, 95, (255, 220, 132), alpha=0.45, power=1.8, additive=True)
        c.fill_ellipse(lx, cord_bottom + 20, 18, 14, (255, 248, 212), alpha=0.98)
        # Lamp dome shade
        c.fill_polygon(
            [(lx - 16, cord_bottom - 20), (lx + 16, cord_bottom - 20), (lx + 52, cord_bottom + 16), (lx - 52, cord_bottom + 16)],
            (46, 28, 20),
            alpha=1.0,
        )
        c.fill_ellipse(lx, cord_bottom + 16, 52, 9, (214, 152, 68), alpha=0.96)
        c.fill_rounded_rect(lx - 14, cord_bottom - 30, lx + 14, cord_bottom - 12, 5, (196, 138, 62), alpha=1.0)
        c.draw_capsule(lx - 12, cord_bottom - 12, lx - 34, cord_bottom + 8, 3.0, (242, 188, 102), alpha=0.45)


def draw_shiba_barista(c):
    # Subtle soft drop shadow behind Shiba for separation
    c.fill_ellipse(425, 435, 215, 245, (32, 14, 8), alpha=0.22, aa=18.0)

    # === TORSO: Cream barista shirt & deep teal canvas apron ===
    # Shoulders / shirt sleeves (clipped nicely behind counter line at y=716)
    c.fill_ellipse(418, 638, 186, 142, (245, 236, 218), alpha=1.0)
    c.fill_ellipse(448, 652, 178, 128, (224, 210, 188), alpha=0.40)  # warm right shadow

    # Shirt collar triangles
    c.fill_polygon([(332, 488), (420, 520), (355, 558)], (252, 246, 234), alpha=1.0)
    c.fill_polygon([(508, 488), (420, 520), (484, 558)], (242, 232, 216), alpha=1.0)

    # Leather apron neck straps
    c.draw_capsule(352, 495, 326, 610, 13, (140, 82, 44), alpha=1.0)
    c.draw_capsule(488, 495, 514, 610, 13, (120, 68, 34), alpha=1.0)
    c.draw_capsule(349, 495, 323, 608, 3.5, (186, 122, 72), alpha=0.55)

    # Main forest-teal apron bib & skirt
    apron_pts = [
        (314, 578),
        (526, 578),
        (556, 745),
        (280, 745),
    ]
    c.fill_polygon(apron_pts, (31, 78, 75), alpha=1.0)
    # Apron sunlit left highlight panel
    c.fill_polygon([(314, 578), (412, 578), (402, 745), (280, 745)], (44, 104, 98), alpha=0.55)
    # Apron right shadow fold
    c.fill_polygon([(470, 578), (526, 578), (556, 745), (482, 745)], (18, 50, 48), alpha=0.55)
    # Apron top stitched hem
    c.draw_capsule(316, 588, 524, 588, 2.2, (226, 198, 148), alpha=0.45)
    # Brass grommets on strap attachments
    for gx, gy in ((326, 594), (514, 594)):
        c.fill_circle(gx, gy, 10, (198, 146, 66), alpha=1.0)
        c.fill_circle(gx, gy, 5, (48, 32, 22), alpha=1.0)
        c.fill_circle(gx - 2, gy - 2, 2.2, (255, 232, 168), alpha=0.85)
    # Apron front pocket (partially peeking above counter)
    c.fill_rounded_rect(356, 650, 484, 738, 10, (24, 64, 61), alpha=1.0)
    c.draw_capsule(364, 658, 476, 658, 2.0, (226, 198, 148), alpha=0.52)
    # Minimalist tiny stitched coffee-heart emblem on pocket (no text)
    draw_heart(c, 420, 690, 12, (226, 198, 148), alpha=0.52)

    # Dapper crimson bow tie right under the Shiba's chin
    bx, by = 420, 536
    c.fill_polygon([(bx, by), (bx - 48, by - 26), (bx - 52, by + 24)], (178, 34, 52), alpha=1.0)
    c.fill_polygon([(bx, by), (bx + 48, by - 26), (bx + 52, by + 24)], (152, 26, 42), alpha=1.0)
    # Highlight creases on bow tie
    c.fill_polygon([(bx - 6, by - 3), (bx - 40, by - 19), (bx - 44, by + 4)], (218, 62, 78), alpha=0.65)
    c.fill_polygon([(bx + 6, by - 3), (bx + 40, by - 19), (bx + 44, by + 4)], (198, 52, 68), alpha=0.55)
    c.fill_rounded_rect(bx - 14, by - 14, bx + 14, by + 14, 7, (132, 22, 36), alpha=1.0)
    c.fill_ellipse(bx - 4, by - 5, 5, 4, (238, 102, 114), alpha=0.55)

    # === SHIBA HEAD ===
    hx, hy = 418, 336

    # Back fur rim for warm glow contrast
    c.fill_ellipse(hx - 6, hy - 8, 168, 152, (255, 194, 118), alpha=0.22, aa=6.0)

    # Fluffy Shiba ears (triangular fox ears)
    # Left ear
    c.fill_polygon([(274, 266), (254, 112), (374, 200)], (214, 116, 38), alpha=1.0)
    c.fill_polygon([(274, 266), (254, 112), (314, 202)], (236, 140, 56), alpha=0.65)
    c.fill_polygon([(292, 246), (274, 148), (350, 206)], (248, 212, 174), alpha=1.0)
    c.fill_polygon([(298, 238), (284, 168), (336, 208)], (238, 172, 138), alpha=0.45)

    # Right ear (slightly angled toward the pour)
    c.fill_polygon([(468, 202), (578, 108), (566, 266)], (196, 98, 30), alpha=1.0)
    c.fill_polygon([(490, 208), (560, 146), (546, 246)], (242, 202, 162), alpha=1.0)
    c.fill_polygon([(498, 212), (548, 168), (538, 238)], (228, 158, 124), alpha=0.48)

    # Main fluffy Shiba cranium & chubby cheeks
    c.fill_ellipse(hx, hy - 4, 166, 152, (224, 126, 40), alpha=1.0)
    c.fill_ellipse(hx - 24, hy - 28, 138, 120, (240, 148, 56), alpha=0.58)  # golden rim light
    c.fill_ellipse(hx - 106, hy + 36, 74, 62, (230, 134, 44), alpha=1.0)  # left cheek fluff
    c.fill_ellipse(hx + 108, hy + 38, 74, 62, (206, 110, 34), alpha=1.0)  # right cheek fluff

    # Iconic crisp cream Shiba face mask (cheeks, muzzle, chin)
    c.fill_ellipse(hx, hy + 68, 142, 92, (252, 236, 208), alpha=1.0)
    c.fill_ellipse(hx - 78, hy + 46, 86, 62, (254, 241, 216), alpha=1.0)
    c.fill_ellipse(hx + 82, hy + 48, 86, 62, (246, 226, 194), alpha=1.0)
    c.fill_ellipse(hx, hy + 56, 76, 66, (255, 246, 228), alpha=1.0)
    # Soft forehead cream widow's-peak dip
    c.fill_ellipse(hx, hy - 2, 72, 48, (224, 126, 40), alpha=1.0)

    # Signature Shiba cream eyebrow spots (expressive!)
    c.fill_ellipse(358, 286, 23, 14, (254, 240, 212), alpha=0.96, angle=0.35)
    c.fill_ellipse(484, 290, 23, 14, (250, 232, 200), alpha=0.96, angle=-0.38)

    # Fluffy inner-ear cheek tufts
    c.fill_polygon([(288, 232), (318, 206), (314, 240)], (254, 234, 204), alpha=0.9)
    c.fill_polygon([(548, 232), (518, 206), (522, 240)], (248, 224, 192), alpha=0.9)

    # Subtle whisker dots on cream muzzle
    for wx, wy in ((378, 404), (368, 412), (384, 416), (470, 404), (480, 412), (464, 416)):
        c.fill_circle(wx, wy, 2.2, (166, 124, 88), alpha=0.55)

    # Cheek blush (cute warm peach glow)
    c.fill_ellipse(314, 386, 30, 18, (242, 124, 110), alpha=0.34)
    c.fill_ellipse(528, 390, 30, 18, (242, 124, 110), alpha=0.30)

    # === FOCUSED FACE: Eyes gazing right at the latte pour! ===
    # Left eye
    ex1, ey1 = 360, 336
    c.fill_ellipse(ex1, ey1, 24, 22, (30, 18, 14), alpha=1.0)
    # Subtle pupil shift down-right toward the cup
    c.fill_circle(ex1 + 6, ey1 + 4, 10, (12, 6, 4), alpha=0.95)
    c.fill_circle(ex1 - 6, ey1 - 7, 7.5, (255, 255, 255), alpha=0.96)
    c.fill_circle(ex1 + 8, ey1 + 8, 3.8, (255, 248, 232), alpha=0.90)

    # Right eye
    ex2, ey2 = 482, 340
    c.fill_ellipse(ex2, ey2, 24, 22, (30, 18, 14), alpha=1.0)
    c.fill_circle(ex2 + 6, ey2 + 4, 10, (12, 6, 4), alpha=0.95)
    c.fill_circle(ex2 - 6, ey2 - 7, 7.5, (255, 255, 255), alpha=0.96)
    c.fill_circle(ex2 + 8, ey2 + 8, 3.8, (255, 248, 232), alpha=0.90)

    # Determined furrowed eyelids / brows angled inward in intense focus
    c.draw_capsule(330, 305, 386, 320, 6.0, (98, 46, 18), alpha=0.96)
    c.draw_capsule(456, 324, 512, 309, 6.0, (92, 42, 16), alpha=0.96)

    # Shiny dark Shiba nose
    nx, ny = 424, 384
    c.fill_ellipse(nx, ny, 22, 15, (38, 22, 18), alpha=1.0)
    c.fill_ellipse(nx, ny + 4, 16, 10, (24, 14, 12), alpha=1.0)
    c.fill_ellipse(nx - 6, ny - 5, 7, 4, (255, 242, 230), alpha=0.72, angle=-0.25)

    # Cute Shiba muzzle & THE GAG: tongue sticking out in laser focus!
    c.draw_capsule(nx, ny + 10, nx, 412, 4.0, (66, 38, 28), alpha=0.92)
    c.draw_quad_bezier((388, 412), (406, 426), (nx, 410), 4.0, 4.0, (66, 38, 28), alpha=0.92)
    c.draw_quad_bezier((nx, 410), (446, 426), (464, 412), 4.0, 4.0, (66, 38, 28), alpha=0.92)

    # Pink tongue sticking out to the right side in deep concentration
    tongue_pts = [
        (434, 417),
        (466, 416),
        (472, 446),
        (458, 464),
        (438, 460),
        (428, 442),
    ]
    c.fill_polygon(tongue_pts, (238, 102, 124), alpha=1.0)
    c.fill_ellipse(451, 446, 22, 20, (238, 102, 124), alpha=1.0, angle=0.22)
    c.fill_ellipse(448, 441, 14, 10, (255, 162, 178), alpha=0.65, angle=0.25)
    c.draw_capsule(446, 422, 454, 448, 2.2, (192, 62, 84), alpha=0.65)
    # Re-draw crisp mouth lip line over top edge of tongue
    c.draw_quad_bezier((nx, 410), (446, 426), (468, 412), 4.2, 3.8, (66, 38, 28), alpha=0.96)

    # Cute single concentration sweat drop near right temple
    sdx, sdy = 560, 294
    c.fill_polygon([(sdx, sdy - 24), (sdx + 13, sdy + 4), (sdx - 13, sdy + 4)], (178, 232, 252), alpha=0.96)
    c.fill_circle(sdx, sdy + 4, 13, (178, 232, 252), alpha=0.96)
    c.fill_circle(sdx - 4, sdy + 1, 4.5, (255, 255, 255), alpha=0.92)


def draw_counter(c):
    # Thick warm walnut-oak wooden counter top
    cy0, cy1 = 716, 824
    c.fill_linear_grad_rect(0, cy0, WIDTH, cy1, (158, 96, 52), (112, 64, 32))
    # Subtle wood grain stripes across counter
    grain_bands = [
        (728, 3, (196, 132, 78), 0.25),
        (742, 4, (86, 46, 20), 0.22),
        (760, 2, (186, 122, 68), 0.22),
        (778, 5, (78, 40, 18), 0.24),
        (798, 3, (168, 108, 60), 0.20),
        (812, 4, (72, 36, 16), 0.26),
    ]
    for gy, gh, gc, ga in grain_bands:
        c.fill_rect(0, gy, WIDTH, gy + gh, gc, alpha=ga)
    # Bright warm bevel rim on front & back edges of counter
    c.fill_rect(0, cy0, WIDTH, cy0 + 5, (238, 182, 118), alpha=0.58)
    c.fill_rect(0, cy1 - 8, WIDTH, cy1, (64, 34, 16), alpha=0.88)

    # Dark fluted espresso counter front apron
    c.fill_linear_grad_rect(0, cy1, WIDTH, HEIGHT, (48, 26, 16), (22, 11, 7))
    for x in range(0, WIDTH, 48):
        c.fill_rect(x, cy1, x + 6, HEIGHT, (18, 9, 5), alpha=0.58)
        c.fill_rect(x + 7, cy1, x + 12, HEIGHT, (98, 58, 34), alpha=0.18)


def draw_counter_props(c):
    # Left side: folded cream linen napkin + brushed espresso tamper
    c.fill_ellipse(165, 768, 92, 22, (36, 18, 10), alpha=0.32)
    c.fill_polygon([(86, 754), (218, 742), (258, 772), (118, 788)], (232, 220, 198), alpha=0.98)
    c.fill_polygon([(118, 788), (258, 772), (258, 778), (118, 794)], (188, 172, 148), alpha=0.98)
    # Minimalist wooden tamper on napkin
    c.fill_ellipse(174, 760, 26, 9, (182, 194, 204), alpha=1.0)
    c.fill_rect(148, 746, 200, 760, (164, 178, 190), alpha=1.0)
    c.fill_ellipse(174, 746, 26, 9, (226, 234, 240), alpha=1.0)
    c.fill_rounded_rect(162, 694, 186, 748, 10, (98, 52, 26), alpha=1.0)
    c.fill_ellipse(174, 696, 18, 14, (118, 64, 34), alpha=1.0)
    c.fill_ellipse(169, 691, 6, 4, (196, 128, 76), alpha=0.55)

    # Right side: 3 glossy roasted coffee beans scattered near saucer
    beans = [(845, 766, 0.3), (882, 754, -0.5), (904, 778, 0.8)]
    for bx, by, ang in beans:
        c.fill_ellipse(bx + 2, by + 5, 16, 10, (28, 14, 8), alpha=0.38, angle=ang)
        c.fill_ellipse(bx, by, 16, 10, (78, 40, 20), alpha=1.0, angle=ang)
        c.fill_ellipse(bx - 3, by - 2, 7, 3.5, (148, 86, 48), alpha=0.55, angle=ang)
        c.draw_capsule(
            bx - 10 * math.cos(ang),
            by - 10 * math.sin(ang),
            bx + 10 * math.cos(ang),
            by + 10 * math.sin(ang),
            1.6,
            (32, 16, 8),
            alpha=0.88,
        )


def draw_cup_and_latte_art(c):
    cx, cy = 594, 684

    # Soft grounded shadow beneath saucer
    c.fill_ellipse(cx + 8, 778, 148, 30, (24, 10, 4), alpha=0.45, aa=6.0)

    # Glazed off-white ceramic saucer with subtle teal accent rim
    c.fill_ellipse(cx, 764, 138, 28, (186, 168, 144), alpha=1.0)
    c.fill_ellipse(cx, 756, 138, 26, (244, 236, 222), alpha=1.0)
    c.stroke_ellipse(cx, 756, 128, 22, 4.0, (31, 78, 75), alpha=0.82)
    c.fill_ellipse(cx, 758, 88, 16, (214, 198, 174), alpha=0.65)

    # Ceramic cup handle (viewer's right side)
    c.stroke_ellipse(cx + 98, 718, 32, 34, 14.0, (238, 228, 212), alpha=1.0)
    c.stroke_ellipse(cx + 98, 718, 32, 34, 6.0, (255, 250, 240), alpha=0.45)

    # Ceramic cup body (bold plump rounded cup)
    c.fill_ellipse(cx, 738, 98, 36, (212, 198, 176), alpha=1.0)
    cup_pts = [
        (cx - 102, cy),
        (cx + 102, cy),
        (cx + 94, 742),
        (cx - 94, 742),
    ]
    c.fill_polygon(cup_pts, (244, 236, 222), alpha=1.0)
    # Teal barista accent band around middle of cup
    band_pts = [
        (cx - 99, 714),
        (cx + 99, 714),
        (cx + 97, 732),
        (cx - 97, 732),
    ]
    c.fill_polygon(band_pts, (31, 78, 75), alpha=1.0)
    # Cup shading (warm light on left, soft shadow on right)
    c.fill_polygon([(cx + 38, cy), (cx + 102, cy), (cx + 94, 742), (cx + 32, 742)], (148, 128, 108), alpha=0.22)
    c.fill_ellipse(cx - 56, 718, 14, 26, (255, 252, 244), alpha=0.48)

    # Ceramic rim (slightly taller perspective so rosetta heart is super readable)
    c.fill_ellipse(cx, cy, 104, 40, (248, 240, 226), alpha=1.0)
    # Deep velvety espresso crema inside cup (strong contrast for white latte art!)
    c.fill_ellipse(cx, cy + 2, 94, 33, (78, 38, 14), alpha=1.0)
    c.fill_ellipse(cx - 4, cy + 4, 84, 27, (118, 60, 24), alpha=0.84)
    c.fill_ellipse(cx, cy + 2, 74, 22, (144, 78, 32), alpha=0.35)

    # === ROSETTA HEART LATTE ART ===
    milk = (255, 251, 242)
    milk_soft = (244, 226, 200)
    # Subtle outer rosetta base leaf arcs fanning symmetrically
    for i, (wx, wy, rx, ry) in enumerate([
        (cx - 38, cy + 9, 28, 7.5),
        (cx + 38, cy + 9, 28, 7.5),
        (cx - 28, cy + 1, 24, 6.5),
        (cx + 28, cy + 1, 24, 6.5),
        (cx - 18, cy - 7, 18, 5.5),
        (cx + 18, cy - 7, 18, 5.5),
    ]):
        c.fill_ellipse(wx, wy, rx, ry, milk_soft, alpha=0.88, angle=(-0.22 if i % 2 == 0 else 0.22))
    # Crisp central stacked tulip petals + bold pulled heart
    c.fill_ellipse(cx, cy + 16, 28, 7.5, milk, alpha=0.98)
    c.fill_ellipse(cx, cy + 9, 21, 6.5, milk, alpha=0.98)
    draw_heart(c, cx, cy + 4, 21, milk, alpha=0.99)
    c.draw_capsule(cx, cy - 2, cx, cy + 23, 2.2, milk, alpha=0.96)
    # Delicate crema ring at the top-center entry point of the milk stream
    c.stroke_ellipse(cx, cy - 12, 11, 4.0, 2.0, (255, 248, 232), alpha=0.72)
    c.fill_circle(cx - 22, cy + 12, 2.2, milk, alpha=0.85)
    c.fill_circle(cx + 23, cy + 10, 2.0, milk, alpha=0.82)


def draw_pouring_pitcher_and_paws(c):
    # === LEFT PAW (Shiba's right paw): Steadying the ceramic cup on counter! ===
    # Forearm in cream shirt sleeve curving cleanly from left shoulder
    c.draw_capsule(282, 608, 412, 704, 30, (242, 232, 214), alpha=1.0)
    c.draw_capsule(396, 686, 444, 714, 28, (226, 130, 44), alpha=1.0)
    # Soft fluffy orange-to-cream paw resting right against the cup side/rim!
    px, py = 468, 716
    c.fill_ellipse(px + 2, py + 12, 34, 18, (40, 18, 8), alpha=0.28)
    c.fill_ellipse(px, py, 34, 24, (228, 134, 48), alpha=1.0)
    c.fill_ellipse(px + 8, py + 6, 26, 17, (252, 236, 208), alpha=1.0)
    # Three crisp toe dividers so it reads immediately as a cute Shiba paw
    for tx in (px - 6, px + 8, px + 21):
        c.draw_capsule(tx, py + 8, tx + 4, py + 21, 2.2, (112, 56, 24), alpha=0.82)

    # === RIGHT ARM & PAW (Shiba's left paw): Raising the steel milk pitcher! ===
    c.draw_capsule(552, 578, 718, 502, 28, (232, 220, 202), alpha=1.0)
    c.draw_capsule(692, 508, 740, 500, 26, (216, 120, 38), alpha=1.0)
    # Brushed stainless steel milk pitcher (tilted down-left toward the cup!)
    # Pitcher body rotated around (678, 488)
    pcx, pcy = 678, 488
    ang = -0.58  # tilt spout left-downward
    cos_a = math.cos(ang)
    sin_a = math.sin(ang)

    def rot(lx, ly):
        return (pcx + lx * cos_a - ly * sin_a, pcy + lx * sin_a + ly * cos_a)

    # Pitcher handle (right side)
    h1, h2, h3, h4 = rot(52, -32), rot(94, -18), rot(88, 36), rot(44, 40)
    c.draw_cubic_bezier(h1, h2, h3, h4, lambda t: 9.0, (148, 162, 174), alpha=1.0)
    c.draw_cubic_bezier(h1, h2, h3, h4, lambda t: 4.0, (232, 240, 246), alpha=0.58)

    # Pitcher tapered cylindrical body
    p_pts = [rot(-48, -56), rot(54, -56), rot(64, 54), rot(-56, 54)]
    c.fill_polygon(p_pts, (176, 188, 198), alpha=1.0)
    # Dark slate shadow along bottom-right edge
    s_pts = [rot(16, -56), rot(54, -56), rot(64, 54), rot(12, 54)]
    c.fill_polygon(s_pts, (86, 102, 114), alpha=0.68)
    # Crisp vertical white metallic specular reflection streak!
    r_pts = [rot(-28, -54), rot(-8, -54), rot(-12, 52), rot(-34, 52)]
    c.fill_polygon(r_pts, (252, 254, 255), alpha=0.82)
    # Pointed pouring spout extending left-down
    spout_pts = [rot(-46, -56), rot(-96, -34), rot(-50, -14)]
    c.fill_polygon(spout_pts, (218, 226, 234), alpha=1.0)
    # Warm white milk peeking over lip of spout
    milk_lip = [rot(-52, -46), rot(-88, -32), rot(-52, -24)]
    c.fill_polygon(milk_lip, (255, 251, 242), alpha=0.96)
    # Pitcher rounded base
    bx, by = rot(4, 54)
    c.fill_ellipse(bx, by, 60, 12, (112, 126, 138), alpha=1.0, angle=ang)
    # Pitcher open top rim
    tx, ty = rot(3, -56)
    c.fill_ellipse(tx, ty, 52, 14, (74, 88, 100), alpha=1.0, angle=ang)
    c.fill_ellipse(tx - 2, ty + 2, 42, 9, (252, 248, 238), alpha=0.95, angle=ang)

    # Shiba's right paw firmly wrapping around pitcher handle!
    gp_x, gp_y = 746, 502
    c.fill_ellipse(gp_x, gp_y, 33, 27, (216, 120, 38), alpha=1.0, angle=-0.35)
    c.fill_ellipse(gp_x - 8, gp_y - 2, 22, 18, (250, 232, 204), alpha=1.0, angle=-0.35)
    for off in (-9, 2, 13):
        c.draw_capsule(gp_x - 22, gp_y + off - 4, gp_x - 8, gp_y + off, 2.2, (108, 52, 22), alpha=0.82)

    # === GLOSSY MILK STREAM: Spout -> Top edge of Rosetta Heart ===
    sx, sy = rot(-88, -32)
    c.draw_quad_bezier(
        (sx, sy),
        (590, 560),
        (594, 672),
        8.0,
        4.6,
        (255, 252, 244),
        alpha=0.98,
        steps=36,
    )
    # Soft warm-gold edge sheen along milk stream
    c.draw_quad_bezier(
        (sx - 2, sy + 2),
        (586, 560),
        (591, 670),
        3.0,
        1.8,
        (255, 255, 255),
        alpha=0.85,
        steps=32,
    )


def draw_steam(c):
    # Delicate curving steam wisps rising from the hot latte
    wisps = [
        ((562, 654), (532, 608), (578, 560), (546, 508), 0.36, 9.0),
        ((606, 650), (638, 602), (596, 548), (626, 492), 0.28, 8.0),
        ((638, 656), (668, 616), (642, 574), (662, 532), 0.22, 6.5),
    ]
    for p0, p1, p2, p3, a, max_r in wisps:
        c.draw_cubic_bezier(
            p0,
            p1,
            p2,
            p3,
            lambda t, mr=max_r: mr * math.sin(t * math.pi) + 1.5,
            (255, 246, 228),
            alpha=a,
            steps=36,
        )


def render_scene():
    c = Canvas(WIDTH, HEIGHT)
    draw_background(c)
    draw_shiba_barista(c)
    draw_counter(c)
    draw_counter_props(c)
    draw_cup_and_latte_art(c)
    draw_pouring_pitcher_and_paws(c)
    draw_steam(c)
    c.apply_vignette(strength=0.30)
    c.apply_speckle_grain(seed=20261226, strength=2, chroma=0)
    return c


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    out_path = os.path.join(out_dir, "entry.png")
    canvas = render_scene()
    write_png(out_path, WIDTH, HEIGHT, canvas.buf)


if __name__ == "__main__":
    main()
