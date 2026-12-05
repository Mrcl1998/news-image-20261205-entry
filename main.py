"""THE WORLD TODAY - Saturday 5 December 2026.

A broadsheet front page summing up the day's world news, drawn from
scratch with pure Python stdlib: own PNG encoder, own rasterizer and
own embedded 5x7 bitmap font. Writes one image to /output/entry.png
(or MAKEFUN_OUTPUT_DIR). Deterministic: fixed constants only.
"""

import binascii
import os
import struct
import zlib

W = 1024
H = 1024

PAPER = (247, 243, 234)
INK = (22, 22, 22)
RED = (179, 32, 44)
BLUE = (30, 80, 140)
YELLOW = (238, 198, 38)
ORANGE = (228, 108, 28)
SKY = (158, 202, 232)
SEA = (64, 130, 180)
GREY = (110, 108, 100)

# 5x7 bitmap font. Every glyph is 7 rows of 5 bits, "1" = ink.
# Uppercase A-Z, digits, and the punctuation the page uses.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01111", "10000", "10000", "10111", "10001", "10001", "01110"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "11001", "10101", "10011", "10011", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ",": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ".": ("00000", "00000", "00000", "00000", "00000", "00000", "01100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    ":": ("00000", "01100", "00000", "00000", "00000", "01100", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00001", "00010", "00100", "01000", "10000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
}


class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)

    def set_px(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = color[0]
            self.px[i + 1] = color[1]
            self.px[i + 2] = color[2]

    def fill_rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        r, g, b = color
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i] = r
                self.px[i + 1] = g
                self.px[i + 2] = b

    def hline(self, x0, x1, y, color, thick=1):
        for t in range(thick):
            self.fill_rect(x0, y + t, x1 - x0, 1, color)

    def vline(self, x, y0, y1, color, thick=1):
        for t in range(thick):
            self.fill_rect(x + t, y0, 1, y1 - y0, color)

    def line(self, x0, y0, x1, y1, color):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        x, y = x0, y0
        while True:
            self.set_px(x, y, color)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def filled_circle(self, cx, cy, r, color):
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            self.fill_rect(cx - dx, cy + dy, 2 * dx + 1, 1, color)

    def filled_triangle(self, p0, p1, p2, color):
        xs = sorted([p0, p1, p2], key=lambda p: p[1])
        (x0, y0), (x1, y1), (x2, y2) = xs
        if y0 == y2:
            return
        for y in range(y0, y2 + 1):
            if y < y1:
                t0 = 0.0 if y1 == y0 else (y - y0) / (y1 - y0)
                xa = x0 + (x1 - x0) * t0
            else:
                t0 = 0.0 if y2 == y1 else (y - y1) / (y2 - y1)
                xa = x1 + (x2 - x1) * t0
            t1 = (y - y0) / (y2 - y0)
            xb = x0 + (x2 - x0) * t1
            lo, hi = (xa, xb) if xa <= xb else (xb, xa)
            self.fill_rect(int(lo), y, int(hi) - int(lo) + 1, 1, color)

    def text_width(self, text, scale):
        return (len(text) * 6 - 1) * scale

    def draw_text(self, text, x, y, scale, color):
        cx = x
        for ch in text:
            glyph = FONT.get(ch, FONT[" "])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "1":
                        self.fill_rect(cx + col * scale, y + row * scale,
                                       scale, scale, color)
            cx += 6 * scale

    def draw_text_centered(self, text, cx, y, scale, color):
        self.draw_text(text, cx - self.text_width(text, scale) // 2,
                       y, scale, color)

    def wrap(self, text, scale, max_px):
        """Greedy word wrap; returns a list of lines, each <= max_px wide."""
        max_chars = max_px // (6 * scale)
        lines = []
        for para in text.split("\n"):
            words = para.split(" ")
            cur = ""
            for word in words:
                trial = word if not cur else cur + " " + word
                if len(trial) <= max_chars:
                    cur = trial
                else:
                    if cur:
                        lines.append(cur)
                    cur = word
            if cur:
                lines.append(cur)
        return lines


def write_png(canvas, path):
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)
        raw += canvas.px[y * stride:(y + 1) * stride]
    data = zlib.compress(bytes(raw), 9)

    def chunk(tag, payload):
        out = struct.pack(">I", len(payload)) + tag + payload
        out += struct.pack(">I", binascii.crc32(tag + payload) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", data)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


# ---------------------------------------------------------------------------
# Page layout: broadsheet front page, 1024 x 1024.
# ---------------------------------------------------------------------------

def draw_masthead(c):
    c.draw_text_centered("THE WORLD TODAY", W // 2, 34, 7, INK)
    c.hline(32, 992, 96, INK, 2)
    c.draw_text_centered("SATURDAY, 5 DECEMBER 2026", W // 2, 106, 3, INK)
    c.fill_rect(32, 132, 960, 4, RED)


def draw_lead(c):
    # Kicker + headline, left column x=32..648.
    c.draw_text("LEAD STORY - SAROV, RUSSIA", 32, 150, 2, RED)
    c.draw_text("FIRE AT NUCLEAR", 32, 176, 4, INK)
    c.draw_text("CENTRE KILLS FIVE", 32, 212, 4, INK)
    deck = ("FIRE AT RUSSIA'S LARGEST NUCLEAR RESEARCH CENTRE KILLS "
            "FIVE PERSONNEL. OFFICIALS SAY THERE IS NO RADIATION RISK "
            "TO THE ENVIRONMENT.")
    lines = c.wrap(deck, 2, 600)
    y = 258
    for line in lines:
        c.draw_text(line, 32, y, 2, INK)
        y += 18
    c.draw_text("SAROV, RUSSIA - 5 DECEMBER 2026", 32, 356, 2, RED)
    # Illustration, right column x=668..992, y=150..380.
    draw_lead_art(c, 668, 150, 324, 230)


def draw_lead_art(c, x, y, w, h):
    # Facility blocks.
    c.fill_rect(x + 10, y + 120, 120, h - 120, INK)
    c.fill_rect(x + 140, y + 90, 90, h - 90, INK)
    c.fill_rect(x + 240, y + 140, 70, h - 140, INK)
    # Chimney stack.
    c.fill_rect(x + 250, y + 40, 26, 110, INK)
    c.fill_rect(x + 244, y + 34, 38, 8, INK)
    # Windows.
    for wy in (y + 140, y + 165, y + 190):
        for wx in (x + 24, x + 52, x + 80, x + 108):
            c.fill_rect(wx, wy, 10, 12, YELLOW)
    for wy in (y + 108, y + 133, y + 158):
        for wx in (x + 154, x + 178, x + 202):
            c.fill_rect(wx, wy, 10, 12, YELLOW)
    # Flames over the roof.
    c.filled_triangle((x + 30, y + 120), (x + 55, y + 62), (x + 80, y + 120), ORANGE)
    c.filled_triangle((x + 60, y + 120), (x + 82, y + 78), (x + 104, y + 120), RED)
    c.filled_triangle((x + 160, y + 90), (x + 182, y + 44), (x + 204, y + 90), ORANGE)
    c.filled_triangle((x + 250, y + 34), (x + 263, y + 8), (x + 276, y + 34), RED)
    # Sparks.
    for sx, sy in ((x + 48, y + 52), (x + 92, y + 66), (x + 176, y + 34),
                   (x + 210, y + 60), (x + 296, y + 20)):
        c.filled_circle(sx, sy, 3, ORANGE)
    # Radiation trefoil motif, top right.
    tx, ty, tr = x + 268, y + 8 + 40, 34
    c.filled_circle(tx, ty, tr, YELLOW)
    import math
    for base in (90, 210, 330):
        a0 = math.radians(base - 28)
        a1 = math.radians(base + 28)
        p0 = (tx, ty)
        p1 = (tx + int(tr * math.cos(a0)), ty + int(tr * math.sin(a0)))
        p2 = (tx + int(tr * math.cos(a1)), ty + int(tr * math.sin(a1)))
        c.filled_triangle(p0, p1, p2, INK)
    c.filled_circle(tx, ty, 9, INK)
    c.filled_circle(tx, ty, 3, YELLOW)
    # Ground line.
    c.hline(x, x + w, y + h, INK, 2)


def draw_second(c):
    c.hline(32, 992, 442, INK, 2)
    c.draw_text("HAVANA, CUBA", 32, 456, 2, RED)
    c.draw_text("CUBA CONDEMNS 'FLAGRANT'", 32, 478, 3, INK)
    c.draw_text("AIRSPACE VIOLATION", 32, 506, 3, INK)
    deck = ("A MILITARY JET FLEW OVER HAVANA, CUBA SAYS, IN THE "
            "MOST-REPORTED WORLD STORY OF THE MORNING.")
    lines = c.wrap(deck, 2, 620)
    y = 538
    for line in lines:
        c.draw_text(line, 32, y, 2, INK)
        y += 18
    draw_jet_art(c, 700, 452, 292, 122)


def draw_jet_art(c, x, y, w, h):
    # Sky, sun, clouds.
    c.filled_circle(x + 250, y + 26, 16, YELLOW)
    c.filled_circle(x + 60, y + 22, 12, (255, 255, 255))
    c.filled_circle(x + 76, y + 18, 14, (255, 255, 255))
    c.filled_circle(x + 92, y + 22, 12, (255, 255, 255))
    # Sea + coastline.
    c.fill_rect(x, y + h - 26, w, 26, SEA)
    c.hline(x, x + w, y + h - 26, INK, 2)
    c.fill_rect(x, y + h - 34, w, 8, (232, 222, 190))
    # Jet silhouette flying right, with contrail.
    jx, jy = x + 90, y + 62
    c.filled_triangle((jx, jy - 6), (jx + 86, jy), (jx, jy + 6), INK)
    c.filled_triangle((jx + 30, jy), (jx + 52, jy - 22), (jx + 62, jy), INK)
    c.filled_triangle((jx + 30, jy), (jx + 52, jy + 22), (jx + 62, jy), INK)
    c.filled_triangle((jx + 6, jy - 4), (jx + 22, jy - 16), (jx + 26, jy - 2), INK)
    c.line(jx - 70, jy + 2, jx - 4, jy, GREY)
    c.line(jx - 70, jy + 6, jx - 4, jy + 4, GREY)


GRID = [
    ("FORT HOOD, USA", "ARMY EXECUTION AFTER 65 YEARS",
     "HASAN, WHO KILLED 13 IN 2009, FACES A FIRING SQUAD TODAY."),
    ("PAPUA, INDONESIA", "DEATH TOLL IN UNREST HITS 62",
     "POLICE SAY AT LEAST 62 KILLED AFTER ANNIVERSARY."),
    ("WASHINGTON", "BOLTON JAILED FOR SIX MONTHS",
     "EX-TRUMP ADVISER JAILED OVER CLASSIFIED FILES."),
    ("BALOCHISTAN, PAKISTAN", "HOSTAGES TAKEN AT COPPER MINE",
     "MILITANTS ATTACK REKO DIQ CAMP; RESCUE UNDER WAY."),
    ("MADAGASCAR", "WARRANT FOR EX-PRESIDENT",
     "RAJOELINA, EX-PM NTSAY WANTED OVER ARMS CHARGES."),
    ("TUNISIA", "23 MIGRANTS DIE AS BOAT SINKS",
     "AT LEAST 23 DIE AS BOAT SINKS OFF TUNISIAN COAST."),
]


def draw_grid(c):
    xs = (32, 357, 682)
    ys = (588, 744)
    bw, bh = 309, 140
    for i, (kicker, headline, deck) in enumerate(GRID):
        bx = xs[i % 3]
        by = ys[i // 3]
        c.fill_rect(bx, by, bw, 1, INK)
        c.fill_rect(bx, by + bh - 1, bw, 1, INK)
        c.fill_rect(bx, by, 1, bh, INK)
        c.fill_rect(bx + bw - 1, by, 1, bh, INK)
        c.draw_text(kicker, bx + 12, by + 10, 2, RED)
        lines = c.wrap(headline, 3, bw - 24)
        y = by + 32
        for line in lines:
            c.draw_text(line, bx + 12, y, 3, INK)
            y += 27
        dlines = c.wrap(deck, 2, bw - 24)
        y = by + 32 + 2 * 27 + 2
        for line in dlines:
            c.draw_text(line, bx + 12, y, 2, INK)
            y += 18


def draw_ticker(c):
    c.fill_rect(32, 900, 960, 76, RED)
    ticker = ("GAZA RAINS FLOOD CAMPS; BOY, 5, DROWNS . CHARLES, TECH "
              "CHIEFS SET AI PRINCIPLES . TRUMP: PUTIN UNLIKELY AT "
              "G20 . HUANG FACES HOUSE PANEL 10 DEC . KUNO "
              "CHEETAH HAS 4 CUBS; INDIA TOTAL 66 . INDIA LIFTS RATE "
              "TO 6% . KIM ENDS CHINA STATE VISIT")
    lines = c.wrap(ticker, 2, 936)
    y = 906
    for line in lines:
        c.draw_text(line, 44, y, 2, (255, 255, 255))
        y += 18


def draw_footer(c):
    c.draw_text_centered(
        "SATURDAY, 5 DECEMBER 2026 - THE WORLD TODAY - ALL THE NEWS IN ONE IMAGE",
        W // 2, 984, 2, INK)


def main():
    c = Canvas(W, H, PAPER)
    # Double border.
    c.fill_rect(10, 10, W - 20, 3, INK)
    c.fill_rect(10, H - 13, W - 20, 3, INK)
    c.fill_rect(10, 10, 3, H - 20, INK)
    c.fill_rect(W - 13, 10, 3, H - 20, INK)
    draw_masthead(c)
    draw_lead(c)
    draw_second(c)
    draw_grid(c)
    draw_ticker(c)
    draw_footer(c)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(c, os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
