
import pygame
import random
import math
import sys

pygame.init()

# ==================================
# SCREEN SETUP - VERTICAL 9:16
# ==================================

W, H = 540, 960

screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("Christmas Pixel Tree 2026")

clock = pygame.time.Clock()

# Low resolution pixel canvas
GW, GH = 270, 480
canvas = pygame.Surface((GW, GH))

# Fonts
font = pygame.font.SysFont("consolas", 8, bold=True)
small_font = pygame.font.SysFont("consolas", 7)
title_font = pygame.font.SysFont("consolas", 17, bold=True)

# Colors
BLACK = (2, 4, 12)
GREEN = (15, 210, 80)
DARK_GREEN = (5, 100, 40)
GOLD = (255, 205, 35)
YELLOW = (255, 245, 100)
RED = (255, 35, 50)
BLUE = (40, 100, 255)
WHITE = (235, 245, 255)

# ==================================
# STAR BACKGROUND
# ==================================

stars = []

for i in range(250):
    stars.append([
        random.randint(0, GW),
        random.randint(0, GH),
        random.choice([1, 1, 1, 2]),
        random.randint(1, 100)
    ])

def draw_stars(frame):

    for x, y, size, phase in stars:

        brightness = 0.5 + 0.5 * math.sin(
            frame * 0.04 + phase
        )

        color = (
            int(100 + 150 * brightness),
            int(110 + 140 * brightness),
            255
        )

        pygame.draw.rect(
            canvas, color,
            (x, y, size, size)
        )

# ==================================
# PIXEL TREE PARTICLES
# ==================================

tree_pixels = []

for i in range(2200):

    y = random.uniform(115, 365)

    # Tree width increases towards bottom
    width = (y - 90) * 0.65

    x = GW / 2 + random.uniform(-width, width)

    # Keep particles inside triangular tree
    if abs(x - GW / 2) < width:

        color = random.choice([
            GREEN, GREEN, GREEN,
            DARK_GREEN, (25, 180, 70),
            (40, 220, 90)
        ])

        char = random.choice([
            ".", ".", "*", "+", ":", "o", "x"
        ])

        tree_pixels.append([
            x, y, color, char,
            random.random() * 6.28
        ])

# ==================================
# TREE LIGHTS
# ==================================

lights = []

for i in range(85):

    y = random.uniform(130, 360)
    width = (y - 90) * 0.60

    x = GW / 2 + random.uniform(-width, width)

    lights.append([
        x, y,
        random.choice([RED, GOLD, BLUE, WHITE]),
        random.random() * 6
    ])

# ==================================
# GLOWING STAR
# ==================================

def draw_star(frame):

    x, y = GW // 2, 95

    glow = 0.7 + 0.3 * math.sin(frame * 0.08)

    pygame.draw.circle(
        canvas, (90, 65, 15), (x, y), 15
    )

    pygame.draw.circle(
        canvas, GOLD, (x, y), 9
    )

    pygame.draw.circle(
        canvas, YELLOW, (x, y), 5
    )

    # Star rays
    for angle in range(0, 360, 45):

        rad = math.radians(angle)

        x2 = x + math.cos(rad) * 17
        y2 = y + math.sin(rad) * 17

        pygame.draw.line(
            canvas, GOLD,
            (x, y), (int(x2), int(y2)), 2
        )

# ==================================
# CHRISTMAS GIFTS
# ==================================

def draw_gift(x, y, color, size):

    # Shadow
    pygame.draw.rect(
        canvas, (25, 20, 35),
        (x+2, y+size, size+3, 4)
    )

    # Gift body
    pygame.draw.rect(
        canvas, color,
        (x, y, size, size)
    )

    # Ribbon
    pygame.draw.rect(
        canvas, GOLD,
        (x + size//2 - 2, y, 4, size)
    )

    pygame.draw.rect(
        canvas, GOLD,
        (x, y + size//2, size, 3)
    )

    # Bow
    pygame.draw.rect(
        canvas, WHITE,
        (x+size//2-5, y-5, 5, 5)
    )

    pygame.draw.rect(
        canvas, WHITE,
        (x+size//2+1, y-5, 5, 5)
    )

def draw_gifts():

    draw_gift(48, 365, BLUE, 35)
    draw_gift(185, 365, RED, 33)
    draw_gift(215, 380, WHITE, 23)
    draw_gift(20, 390, RED, 22)

# ==================================
# TREE PARTICLE ANIMATION
# ==================================

def draw_tree(frame, progress):

    for x, y, color, char, phase in tree_pixels:

        if y > 365:
            continue

        # Build from top to bottom
        if y > 115 + progress * 250:
            continue

        twinkle = (
            math.sin(frame * 0.07 + phase)
            + 1
        ) / 2

        brightness = 0.65 + twinkle * 0.35

        c = (
            int(color[0] * brightness),
            int(color[1] * brightness),
            int(color[2] * brightness)
        )

        image = font.render(char, False, c)

        canvas.blit(image, (int(x), int(y)))

# ==================================
# BLINKING LIGHTS
# ==================================

def draw_lights(frame, progress):

    for x, y, color, phase in lights:

        if y > 115 + progress * 250:
            continue

        glow = math.sin(frame * 0.12 + phase)

        if glow > -0.2:

            pygame.draw.circle(
                canvas, color,
                (int(x), int(y)),
                2
            )

            if glow > 0.65:

                pygame.draw.circle(
                    canvas, WHITE,
                    (int(x), int(y)),
                    1
                )

# ==================================
# SNOWFALL
# ==================================

snow = []

for i in range(120):

    snow.append([
        random.randint(0, GW),
        random.randint(0, GH),
        random.uniform(0.5, 2.5)
    ])

def draw_snow():

    for flake in snow:

        pygame.draw.rect(
            canvas, WHITE,
            (int(flake[0]), int(flake[1]), 1, 2)
        )

        flake[1] += flake[2]

        if flake[1] > GH:

            flake[1] = 0
            flake[0] = random.randint(0, GW)

# ==================================
# FIREWORKS
# ==================================

fireworks = []

def create_firework():

    x = random.randint(20, 250)
    y = random.randint(30, 220)

    color = random.choice([
        RED, GOLD, BLUE, WHITE
    ])

    for i in range(35):

        angle = math.pi * 2 * i / 35

        speed = random.uniform(0.4, 1.5)

        fireworks.append([
            x, y,
            math.cos(angle) * speed,
            math.sin(angle) * speed,
            color, 35
        ])

def draw_fireworks():

    for f in fireworks[:]:

        x, y, vx, vy, color, life = f

        pygame.draw.rect(
            canvas, color,
            (int(x), int(y), 2, 2)
        )

        f[0] += vx
        f[1] += vy
        f[5] -= 1

        if f[5] <= 0:
            fireworks.remove(f)

# ==================================
# ANIMATION TIMELINE
# ==================================

frame = 0
firework_timer = 0

running = True

while running:

    for event in pygame.event.get():

        if event.type == pygame.QUIT:

            running = False

    frame += 1

    canvas.fill(BLACK)

    # Stars
    draw_stars(frame)

    # Timeline: build, dissolve, rebuild
    cycle = frame % 1100

    if cycle < 180:
        progress = 1

    elif cycle < 280:
        progress = 1 - (cycle - 180) / 100

    elif cycle < 580:
        progress = 0

    elif cycle < 850:
        progress = (cycle - 580) / 270

    else:
        progress = 1

    # Tree
    draw_tree(frame, progress)

    # Star
    if progress > 0.8:
        draw_star(frame)

    # Lights
    draw_lights(frame, progress)

    # Gifts
    if progress > 0.8:
        draw_gifts()

    # Snow
    draw_snow()

    # Fireworks
    firework_timer += 1

    if firework_timer > 95:
        create_firework()
        firework_timer = 0

    draw_fireworks()

    # Trunk
    if progress > 0.9:

        pygame.draw.rect(
            canvas, (120, 65, 35),
            (GW//2-7, 365, 14, 20)
        )

    # Ground
    pygame.draw.line(
        canvas, (40, 60, 65),
        (0, 415), (GW, 415), 2
    )

    # Christmas title
    if cycle > 850:

        title = title_font.render(
            "MERRY CHRISTMAS",
            False, GOLD
        )

        canvas.blit(
            title,
            (GW//2-title.get_width()//2, 440)
        )

    # Scale to full screen
    final_image = pygame.transform.scale(
        canvas, (W, H)
    )

    screen.blit(final_image, (0, 0))

    pygame.display.flip()

    clock.tick(30)

pygame.quit()
sys.exit()
