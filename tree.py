
import os
import sys
import time
import math
import random
import shutil

# ==========================================
#        CHRISTMAS ASCII ANIMATION
# ==========================================

WIDTH = 100
HEIGHT = 34
FPS = 15

BLACK = "\033[40m"
RESET = "\033[0m"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
CLEAR = "\033[2J"

COLORS = {
    "W": "\033[97m",       # White
    "Y": "\033[93m",       # Yellow
    "R": "\033[91m",       # Red
    "G": "\033[92m",       # Green
    "B": "\033[96m",       # Cyan
    "O": "\033[38;5;208m", # Orange
    "P": "\033[95m",       # Pink
    "S": "\033[90m",       # Grey
    "D": "\033[38;5;130m", # Brown
}

# Pixel art characters
SLEIGH = [
    "       RRRR       ",
    "      RWWWRR      ",
    "     RWWWWWR      ",
    "      RRRRR       ",
    "   RRRRRRRRRRR    ",
    "  RYYYYYYYYYYYR   ",
    " RYYYYYYYYYYYYYR  ",
    " RRRRRRRRRRRRRRR  ",
    "   Y         Y    ",
    "  YY         YY   ",
    " YYYYYYYYYYYYYYY  "
]

REINDEER = [
    "       Y   Y",
    "      Y Y Y ",
    "       YYY  ",
    "      DDDDD ",
    "     DDDDDDD",
    "    DDDDDDDD",
    "      D  D  ",
    "     D    D ",
]

SANTA = [
    "    RRR    ",
    "   RRRRR   ",
    "    WWW    ",
    "   WWWWW   ",
    "    DDD    ",
    "   RRRRR   ",
]

def new_canvas():
    return [[" " for _ in range(WIDTH)] for _ in range(HEIGHT)], [
        [None for _ in range(WIDTH)] for _ in range(HEIGHT)
    ]

def pixel(canvas, colors, x, y, char, color):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        canvas[y][x] = char
        colors[y][x] = color

def draw_sprite(canvas, colors, sprite, x, y, palette):
    for dy, line in enumerate(sprite):
        for dx, char in enumerate(line):
            if char != " ":
                pixel(
                    canvas, colors,
                    int(x + dx), int(y + dy),
                    "█", palette.get(char, "W")
                )

def draw_stars(canvas, colors, frame):
    random.seed(42)

    for i in range(115):
        x = random.randint(0, WIDTH - 1)
        y = random.randint(0, 23)

        if (i + frame // 3) % 5 == 0:
            char = "✦"
            color = "Y"
        elif (i + frame) % 4 == 0:
            char = "."
            color = "W"
        else:
            char = "·"
            color = "S"

        pixel(canvas, colors, x, y, char, color)

def draw_moon(canvas, colors, frame):
    cx, cy = 64, 5

    for y in range(-3, 4):
        for x in range(-3, 4):
            if x*x + y*y <= 10:
                char = "█"
                color = "Y" if (x+y+frame//5) % 4 == 0 else "W"
                pixel(canvas, colors, cx+x, cy+y, char, color)

def draw_mountains(canvas, colors, frame):
    for x in range(WIDTH):
        wave = (
            math.sin(x * 0.16) * 2.2
            + math.sin(x * 0.07) * 1.5
        )
        peak = int(27 - wave)

        for y in range(peak, HEIGHT):
            if y == peak:
                char = "▲"
                color = "B"
            elif y < peak + 2:
                char = "▒"
                color = "S"
            else:
                char = "░"
                color = "S"

            pixel(canvas, colors, x, y, char, color)

def draw_fireworks(canvas, colors, frame):
    if frame % 180 > 100:
        return

    cx, cy = 30, 9
    radius = (frame % 180) % 35

    if radius > 12:
        return

    for angle in range(0, 360, 30):
        rad = math.radians(angle)
        x = int(cx + math.cos(rad) * radius)
        y = int(cy + math.sin(rad) * radius)

        color = random.choice(["R", "G", "Y", "P", "B"])
        pixel(canvas, colors, x, y, "✦", color)

def draw_particles(canvas, colors, frame, x, y):
    for i in range(25):
        px = int(x - i * 1.5 + random.randint(-2, 2))
        py = int(y + 10 + math.sin(i + frame * 0.2) * 2)

        color = random.choice(["Y", "O", "W"])
        pixel(canvas, colors, px, py, "·", color)

def draw_scene(frame):
    canvas, colors = new_canvas()

    # Background
    draw_stars(canvas, colors, frame)
    draw_moon(canvas, colors, frame)
    draw_mountains(canvas, colors, frame)

    # Animation movement
    x = -25 + (frame * 1.1) % 130
    y = 10 + math.sin(frame * 0.12) * 2

    # Reindeer
    draw_sprite(
        canvas, colors,
        REINDEER,
        x + 29, y + 1,
        {"D": "D", "Y": "Y"}
    )

    # Santa's sleigh
    draw_sprite(
        canvas, colors,
        SLEIGH,
        x, y + 6,
        {"R": "R", "Y": "Y"}
    )

    # Santa
    draw_sprite(
        canvas, colors,
        SANTA,
        x + 5, y + 2,
        {"R": "R", "W": "W", "D": "O"}
    )

    # Reins
    for i in range(12):
        pixel(
            canvas, colors,
            int(x + 17 + i), int(y + 9 - i * 0.2),
            "━", "R"
        )

    # Sleigh golden particle trail
    draw_particles(canvas, colors, frame, x, y)

    # Fireworks
    draw_fireworks(canvas, colors, frame)

    # Christmas greeting
    if frame > 80:
        message = "MERRY CHRISTMAS"
        start = (WIDTH - len(message) * 2) // 2

        for i, char in enumerate(message):
            pixel(
                canvas, colors,
                start + i * 2, 32,
                char, ["R", "G", "Y", "W"][i % 4]
            )

    return canvas, colors

def render(canvas, colors):
    output = []

    for y in range(HEIGHT):
        line = ""
        current_color = None

        for x in range(WIDTH):
            char = canvas[y][x]
            color = colors[y][x]

            if color != current_color:
                line += COLORS.get(color, "")
                current_color = color

            line += char

        output.append(line + RESET)

    sys.stdout.write("\033[H" + "\n".join(output))
    sys.stdout.flush()

def main():
    frame = 0

    os.system("")
    sys.stdout.write(CLEAR + HIDE_CURSOR)

    try:
        while True:
            canvas, colors = draw_scene(frame)
            render(canvas, colors)

            frame += 1
            time.sleep(1 / FPS)

    except KeyboardInterrupt:
        pass

    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()

if __name__ == "__main__":
    main()
