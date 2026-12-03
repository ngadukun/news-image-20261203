#!/usr/bin/env python3
"""The Global Ledger - front page for Thursday 3 December 2026.

Renders an original newspaper front page summing up the day's world
news as a single PNG. Standard library only: the PNG is encoded by
hand (zlib + struct) and every letter comes from a 5x7 bitmap font
embedded below as data tables. No network, no file reads, no writes
other than entry.png into MAKEFUN_OUTPUT_DIR (or the script's own
directory as a fallback).
"""

import os
import struct
import zlib

# ---------------------------------------------------------------- font
# 5x7 bitmap font. Each glyph is 7 rows of 5 bits, "1" = ink.
# Written from scratch for this page; covers A-Z, a-z, 0-9 and the
# punctuation the page needs, plus a few accented letters.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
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
    "a": ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    "b": ("10000", "10000", "11110", "10001", "10001", "10001", "11110"),
    "c": ("00000", "00000", "01110", "10000", "10000", "10001", "01110"),
    "d": ("00001", "00001", "01111", "10001", "10001", "10001", "01111"),
    "e": ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    "f": ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    "g": ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    "h": ("10000", "10000", "11110", "10001", "10001", "10001", "10001"),
    "i": ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    "j": ("00010", "00000", "00110", "00010", "00010", "00010", "10010"),
    "k": ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    "l": ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    "m": ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    "n": ("00000", "00000", "11110", "10001", "10001", "10001", "10001"),
    "o": ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    "p": ("00000", "00000", "11110", "10001", "10001", "11110", "10000"),
    "q": ("00000", "00000", "01111", "10001", "10001", "01111", "00001"),
    "r": ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    "s": ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    "t": ("01000", "01000", "11110", "01000", "01000", "01001", "00110"),
    "u": ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    "v": ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    "w": ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    "x": ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    "y": ("00000", "00000", "10001", "10001", "01111", "00001", "01110"),
    "z": ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "\u201c": ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "\u201d": ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "*": ("00000", "10101", "01110", "10101", "00000", "00000", "00000"),
    "\u2014": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "\u00b7": ("00000", "00000", "00000", "00000", "01100", "01100", "00000"),
    "\u00e1": ("00100", "00010", "01110", "00001", "01111", "10001", "01111"),
    "\u00e9": ("00100", "00010", "01110", "10001", "11111", "10000", "01110"),
    "\u00ed": ("00100", "00010", "01100", "00100", "00100", "00100", "01110"),
    "\u00f3": ("00100", "00010", "01110", "10001", "10001", "10001", "01110"),
    "\u00fa": ("00100", "00010", "10001", "10001", "10001", "10011", "01101"),
    "\u00f1": ("01010", "10101", "11001", "10101", "10001", "10001", "10001"),
}

# ------------------------------------------------------------- PNG out
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(path, width, height, pixels):
    """pixels: bytearray of RGB triples, row-major, top to bottom."""
    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)  # filter: none
        raw += pixels[y * stride:(y + 1) * stride]
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


# -------------------------------------------------------------- canvas
INK = (18, 18, 18)
PAPER = (250, 248, 240)
RED = (158, 22, 22)
GREY = (110, 108, 100)
RULE = (60, 58, 52)


class Page:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(PAPER * (w * h))

    def _set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x, y, w, h, color):
        for yy in range(y, y + h):
            base = (yy * self.w + x) * 3
            self.px[base:base + w * 3] = bytes(color) * w

    def hline(self, x, y, w, color, thick=1):
        self.rect(x, y, w, thick, color)

    def vline(self, x, y, h, color, thick=1):
        self.rect(x, y, thick, h, color)

    def char(self, ch, x, y, scale, color):
        glyph = FONT.get(ch, FONT["?"])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "1":
                    self.rect(x + col * scale, y + row * scale,
                              scale, scale, color)

    def text(self, s, x, y, scale, color=INK):
        cx = x
        for ch in s:
            self.char(ch, cx, y, scale, color)
            cx += 6 * scale
        return cx

    def text_w(self, s, scale):
        return len(s) * 6 * scale - scale

    def center(self, s, y, scale, color=INK, x0=0, x1=None):
        x1 = self.w if x1 is None else x1
        x = x0 + (x1 - x0 - self.text_w(s, scale)) // 2
        self.text(s, x, y, scale, color)
        return x

    def wrap(self, s, scale, max_w):
        """Greedy word wrap; returns list of lines that fit max_w."""
        max_chars = max(1, (max_w + scale) // (6 * scale))
        lines, cur = [], ""
        for word in s.split(" "):
            trial = word if not cur else cur + " " + word
            if len(trial) <= max_chars:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                # hard-split overlong words
                while len(word) > max_chars:
                    lines.append(word[:max_chars])
                    word = word[max_chars:]
                cur = word
        if cur:
            lines.append(cur)
        return lines

    def para(self, s, x, y, scale, max_w, color=INK, leading=None):
        lh = leading if leading is not None else 7 * scale + 4
        for line in self.wrap(s, scale, max_w):
            self.text(line, x, y, scale, color)
            y += lh
        return y

# -------------------------------------------------------------- content
# All stories researched from live sources on 3 December 2026:
# Berkshire Hathaway release; Reuters; BBC; AP; Xinhua via CCTV;
# Chess.com / FIDE; Truth Social via wires. Figures are as reported
# on the day; where a toll was still being verified, the page says so.

LEAD_HEAD = "Buffett dead at 96"
LEAD_STAND = ("Berkshire Hathaway says its chairman emeritus died "
               "peacefully in Omaha on Tuesday.")
LEAD_BODY = ("Warren Buffett, 96, built a failing textile mill into a "
             "$1.2 trillion empire and taught a generation to think of "
             "shares as businesses. Greg Abel, chief executive since "
             "January, runs the company; Howard Buffett chairs the "
             "board. Berkshire will honour him at its annual meeting "
             "in May.")

SPAIN_HEAD = "Spain turns right"
SPAIN_BODY = ("Pedro S\u00e1nchez resigned as Socialist leader on Monday "
              "after voters ended eight years of his rule. The PP won "
              "134 seats and Vox 52 \u2014 186 of 350, clearing the 176 "
              "needed for a majority. Alberto N\u00fa\u00f1ez Feij\u00f3o is "
              "set to form a government with the far right in it for "
              "the first time since Franco.")

STORIES = [
    ("224 feared dead at sea",
     "At least 224 migrants died when a boat from Senegal capsized "
     "off Mauritania on 1 December, the BBC reported. Of 395 aboard, "
     "171 survived; the UN said the toll was still being verified."),
    ("Drone hits German embassy",
     "A Russian drone struck beside Germany's embassy in Kyiv on "
     "Wednesday, shattering windows and setting cars ablaze. At least "
     "19 people were killed across Ukraine, Reuters reported."),
    ("Kim feted in Beijing",
     "Kim Jong Un is on a state visit to China, the first by a North "
     "Korean leader in 44 years. Xi Jinping gave him a 21-gun salute "
     "and tea at Zhongnanhai. Neither side mentioned "
     "denuclearisation."),
    ("Epstein bill goes to Trump",
     "The US Senate unanimously passed a second Epstein files bill on "
     "Wednesday, a day after the House approved it 419-4. Survivors "
     "may now sue over withheld records. Trump has not said if he "
     "will sign it."),    ("Trump: $1.5tn or nothing",
     "President Trump urged Congress on Wednesday to approve a $1.5 "
     "trillion defence budget, writing on Truth Social that the "
     "request \u201ccannot be cut\u201d. Funding runs out on 11 "
     "December."),
    ("Gukesh holds on in Game 7",
     "Defending champion Gukesh Dommaraju drew Game 7 of the World "
     "Chess Championship in Geneva on Wednesday, ending two straight "
     "defeats. Sindarov still leads 4.5-2.5 after seven of 14 games."),
]

MARKETS = [
    "MARKETS \u2014 WEDNESDAY CLOSE",
    "DOW 51,257 +0.63%   S&P 500 7,401 -0.04%   NASDAQ 24,689 -0.45%",
    "GOLD $3,686 +1.6%   WTI $87.48 +1.2%   10-YEAR 5.08%",
]

IN_BRIEF = ("IN BRIEF: The UN vote for a new secretary-general is "
            "deadlocked \u00b7 Germany plans a 6.7bn euro space defence "
            "package \u00b7 Nobel body chief denied a new term.")

FOOTER = ("SOURCES: BERKSHIRE HATHAWAY \u00b7 REUTERS \u00b7 BBC \u00b7 AP "
          "\u00b7 XINHUA \u00b7 CHESS.COM")


# -------------------------------------------------------------- layout
def build():
    W, H = 1024, 1024
    p = Page(W, H)
    MX = 34                      # side margin
    RX = W - MX                  # right edge

    # Masthead
    p.center("THE GLOBAL LEDGER", 20, 7)
    p.hline(MX, 78, RX - MX, RULE, 3)
    p.hline(MX, 84, RX - MX, RULE, 1)

    # Dateline bar
    p.text("THURSDAY 3 DECEMBER 2026", MX, 96, 2)
    p.center("EST. 2026 \u2014 NO. 337", 96, 2, GREY)
    right = "ONE DAY. ONE WORLD. ONE PAGE."
    p.text(right, RX - p.text_w(right, 2), 96, 2)
    p.hline(MX, 116, RX - MX, RULE, 1)

    # --- Lead story (left) + Spain (right) ---
    lead_w = 560
    spain_x = MX + lead_w + 26
    spain_w = RX - spain_x
    y = 130
    p.text(LEAD_HEAD, MX, y, 5, RED)
    y += 5 * 7 + 12
    y = p.para(LEAD_STAND, MX, y, 3, lead_w, leading=25)
    y += 10
    y = p.para(LEAD_BODY, MX, y, 2, lead_w, leading=18)
    lead_bottom = y

    sy = 130
    sy = p.para(SPAIN_HEAD, spain_x, sy, 3, spain_w, RED, leading=25)
    sy += 6
    p.hline(spain_x, sy, spain_w, RULE, 1)
    sy += 10
    sy = p.para(SPAIN_BODY, spain_x, sy, 2, spain_w, leading=18)
    top_bottom = max(lead_bottom, sy)

    # --- Markets strip ---
    strip_y = top_bottom + 14
    p.rect(MX, strip_y, RX - MX, 62, INK)
    p.text(MARKETS[0], MX + 14, strip_y + 8, 2, (250, 248, 240))
    p.text(MARKETS[1], MX + 14, strip_y + 26, 2, (250, 248, 240))
    p.text(MARKETS[2], MX + 14, strip_y + 44, 2, (250, 248, 240))

    # --- Story grid: two rows of three ---
    grid_y = strip_y + 62 + 16
    col_w = 302
    gap = 25
    cols = [MX, MX + col_w + gap, MX + 2 * (col_w + gap)]
    row_pitch = 232
    for row in range(2):
        row_top = grid_y + row * row_pitch
        for ci in range(3):
            idx = row * 3 + ci
            head, body = STORIES[idx]
            x = cols[ci]
            hy = p.para(head, x, row_top, 3, col_w, RED, leading=25)
            p.hline(x, hy + 4, col_w, RULE, 1)
            p.para(body, x, hy + 12, 2, col_w, leading=18)
        if row == 0:
            p.hline(MX, row_top + row_pitch - 8, RX - MX, RULE, 1)

    # --- In Brief + footer ---
    by = grid_y + 2 * row_pitch + 2
    by = p.para(IN_BRIEF, MX, by, 2, RX - MX, leading=18)
    p.hline(MX, by + 8, RX - MX, RULE, 1)
    p.text(FOOTER, MX, by + 18, 2, GREY)
    return p


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if not out_dir:
        out_dir = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(out_dir, exist_ok=True)
    page = build()
    write_png(os.path.join(out_dir, "entry.png"), page.w, page.h, page.px)


if __name__ == "__main__":
    main()
