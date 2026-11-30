
import pygame
import random
import math
import sys

pygame.init()

# ---------------- SCREEN ----------------
W, H = 494, 608
GW, GH = 247, 304

screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("Magical Christmas Night 2026")

canvas = pygame.Surface((GW, GH))
clock = pygame.time.Clock()

# ---------------- COLORS ----------------
BLACK = (2, 3, 15)
WHITE = (245, 245, 255)
RED = (225, 15, 30)
DARK_RED = (130, 8, 20)
GOLD = (255, 205, 35)
YELLOW = (255, 240, 120)
BROWN = (145, 75, 35)
LIGHT_BROWN = (190, 120, 65)
DARK_BROWN = (85, 45, 30)
GREEN = (20, 150, 75)
SNOW = (180, 190, 220)

# ---------------- PIXEL HELPERS ----------------
def px(x, y, color, size=2):
    pygame.draw.rect(
        canvas, color,
        (int(x), int(y), size, size)
    )

def box(x, y, w, h, color):
    pygame.draw.rect(
        canvas, color,
        (int(x), int(y), w, h)
    )

def poly(points, color):
    pygame.draw.polygon(canvas, color, points)

def draw_line(points, color, width=1):
    pygame.draw.lines(canvas, color, False, points, width)

# ---------------- STAR BACKGROUND ----------------
stars = []

for i in range(170):
    stars.append([
        random.randint(0, GW),
        random.randint(0, 240),
        random.choice([1, 1, 2]),
        random.randint(0, 100)
    ])

def draw_stars(frame):
    for x, y, size, phase in stars:
        if (frame + phase) % random.randint(15, 30) != 0:
            px(x, y, WHITE, size)

# ---------------- MOON ----------------
def draw_moon(frame):
    # Glow
    for radius, color in [
        (23, (20, 23, 43)),
        (20, (40, 43, 65)),
        (17, (110, 115, 135))
    ]:
        pygame.draw.circle(canvas, color, (112, 34), radius)

    pygame.draw.circle(canvas, WHITE, (112, 34), 14)

    # Moon craters
    box(106, 26, 4, 3, (205, 210, 225))
    box(116, 31, 5, 3, (210, 215, 225))
    box(107, 39, 3, 4, (210, 215, 225))
    box(119, 40, 3, 2, (210, 215, 225))
    box(101, 33, 3, 2, (220, 225, 235))

    # Moon glow pixels
    if frame % 40 < 20:
        px(132, 28, YELLOW)
        px(92, 45, WHITE)

# ---------------- MOUNTAINS ----------------
def draw_mountains():

    # Back mountain layer
    poly([
        (0, 253), (18, 239), (30, 244),
        (45, 230), (60, 244), (76, 234),
        (95, 249), (113, 232), (130, 246),
        (150, 235), (172, 247), (193, 232),
        (215, 245), (247, 233),
        (247, 304), (0, 304)
    ], (34, 37, 57))

    # Middle mountain layer
    poly([
        (0, 267), (25, 250), (39, 257),
        (58, 245), (78, 260), (100, 247),
        (121, 261), (144, 249), (166, 264),
        (190, 246), (212, 261), (232, 249),
        (247, 255), (247, 304), (0, 304)
    ], (23, 27, 46))

    # Foreground
    poly([
        (0, 279), (20, 270), (43, 277),
        (64, 266), (88, 280), (108, 269),
        (130, 279), (155, 266), (178, 279),
        (205, 267), (226, 280), (247, 272),
        (247, 304), (0, 304)
    ], (13, 17, 34))

    # Snow highlights
    for x, y in [
        (18, 239), (45, 230), (76, 234),
        (113, 232), (150, 235), (193, 232),
        (25, 250), (58, 245), (100, 247),
        (144, 249), (190, 246), (232, 249)
    ]:
        px(x, y, (135, 145, 180), 3)

    # Tiny snow pixels
    for i in range(80):
        x = random.randint(0, 246)
        y = random.randint(265, 303)
        px(x, y, random.choice([
            (65, 75, 105), (110, 120, 150),
            (155, 165, 190)
        ]))

# ---------------- SLEIGH ----------------
def draw_sleigh(x, y):

    # Golden runner shadow
    draw_line([
        (x+2, y+46), (x+10, y+54),
        (x+43, y+54), (x+55, y+49),
        (x+57, y+43)
    ], (160, 115, 20), 3)

    # Runner highlight
    draw_line([
        (x+1, y+44), (x+9, y+51),
        (x+42, y+51), (x+54, y+46),
        (x+57, y+40)
    ], YELLOW, 1)

    # Sleigh body
    poly([
        (x, y+32), (x+8, y+25),
        (x+39, y+25), (x+50, y+30),
        (x+57, y+39), (x+49, y+47),
        (x+12, y+47), (x+4, y+42)
    ], RED)

    # Dark body shading
    poly([
        (x+5, y+36), (x+14, y+40),
        (x+47, y+40), (x+52, y+36),
        (x+47, y+45), (x+12, y+45)
    ], DARK_RED)

    # Golden decoration
    draw_line([
        (x+2, y+32), (x+10, y+28),
        (x+40, y+28), (x+53, y+35)
    ], GOLD, 2)

    draw_line([
        (x+8, y+39), (x+22, y+42),
        (x+44, y+42)
    ], YELLOW, 1)

    # Decorative stars
    px(x+16, y+33, GOLD)
    px(x+29, y+34, YELLOW)
    px(x+42, y+34, GOLD)

    # Sleigh seat
    box(x+12, y+22, 31, 5, GOLD)
    box(x+15, y+19, 26, 3, DARK_RED)

    # Gift boxes
    box(x+35, y+13, 9, 9, GREEN)
    box(x+38, y+13, 2, 9, GOLD)
    box(x+35, y+16, 9, 2, GOLD)

    box(x+44, y+17, 7, 6, RED)
    box(x+47, y+17, 2, 6, GOLD)

# ---------------- SANTA ----------------
def draw_santa(x, y, frame):

    # Body shadow
    box(x+14, y+18, 21, 17, DARK_RED)

    # Red coat
    box(x+13, y+16, 21, 15, RED)
    box(x+16, y+30, 16, 4, RED)

    # Coat highlights
    box(x+15, y+17, 3, 12, (255, 65, 65))
    box(x+19, y+30, 12, 2, WHITE)

    # Belt
    box(x+17, y+26, 15, 3, DARK_RED)
    box(x+25, y+26, 4, 3, GOLD)

    # Face
    box(x+19, y+7, 12, 12, (255, 190, 145))
    box(x+21, y+9, 2, 2, (50, 35, 35))
    box(x+28, y+9, 2, 2, (50, 35, 35))

    # Nose
    box(x+30, y+12, 3, 2, (255, 140, 115))

    # Beard
    poly([
        (x+18, y+15), (x+32, y+15),
        (x+32, y+20), (x+27, y+23),
        (x+21, y+21), (x+17, y+18)
    ], WHITE)

    # Beard detail
    box(x+21, y+18, 3, 3, (205, 210, 220))
    box(x+28, y+17, 3, 3, WHITE)

    # Santa hat
    poly([
        (x+17, y+8), (x+18, y+1),
        (x+25, y-5), (x+31, y+5),
        (x+34, y+9)
    ], RED)

    # Hat shade
    poly([
        (x+19, y+6), (x+25, y-2),
        (x+29, y+6)
    ], (255, 65, 65))

    # Hat fur
    box(x+17, y+7, 17, 4, WHITE)
    box(x+25, y-6, 5, 5, WHITE)

    # Arm
    draw_line([
        (x+14, y+20), (x+9, y+24),
        (x+12, y+28)
    ], RED, 4)

    box(x+10, y+26, 4, 4, WHITE)

    # Legs
    box(x+18, y+33, 5, 5, DARK_RED)
    box(x+28, y+33, 5, 5, DARK_RED)

    # Boots
    box(x+16, y+36, 8, 3, BLACK)
    box(x+27, y+36, 8, 3, BLACK)

    # Bag
    box(x+3, y+16, 9, 12, (125, 65, 25))
    box(x+5, y+14, 7, 3, GOLD)
    box(x+5, y+20, 5, 3, (180, 100, 35))

# ---------------- REINDEER ----------------
def draw_reindeer(x, y, frame):

    leg_offset = 2 if frame % 20 < 10 else 0

    # Tail
    poly([
        (x+5, y+20), (x, y+14),
        (x+10, y+17)
    ], LIGHT_BROWN)

    # Body
    poly([
        (x+10, y+15), (x+18, y+9),
        (x+40, y+10), (x+51, y+17),
        (x+45, y+26), (x+20, y+27),
        (x+10, y+23)
    ], BROWN)

    # Body highlight
    poly([
        (x+15, y+15), (x+23, y+12),
        (x+38, y+13), (x+46, y+19),
        (x+38, y+22), (x+20, y+21)
    ], LIGHT_BROWN)

    # Neck
    poly([
        (x+43, y+17), (x+48, y+5),
        (x+57, y+5), (x+57, y+22),
        (x+48, y+26)
    ], BROWN)

    # Neck highlight
    box(x+49, y+8, 4, 12, LIGHT_BROWN)

    # Head
    poly([
        (x+51, y+5), (x+56, y-1),
        (x+66, y+1), (x+70, y+7),
        (x+66, y+13), (x+55, y+12)
    ], LIGHT_BROWN)

    # Muzzle
    box(x+66, y+7, 8, 5, (205, 145, 90))

    # Nose
    box(x+72, y+7, 4, 4, RED)

    # Eye
    box(x+65, y+3, 2, 2, BLACK)
    px(x+65, y+2, WHITE)

    # Ears
    poly([
        (x+55, y+1), (x+51, y-7),
        (x+60, y-2)
    ], BROWN)

    # Antlers
    draw_line([
        (x+59, y+1), (x+57, y-7),
        (x+51, y-12)
    ], GOLD, 2)

    draw_line([
        (x+57, y-7), (x+62, y-12)
    ], GOLD, 2)

    draw_line([
        (x+65, y+1), (x+69, y-7),
        (x+75, y-10)
    ], GOLD, 2)

    draw_line([
        (x+69, y-7), (x+67, y-13)
    ], GOLD, 2)

    # Legs animated
    for lx in [20, 30, 43, 49]:
        lift = leg_offset if lx in [20, 43] else -leg_offset

        draw_line([
            (x+lx, y+23),
            (x+lx-2, y+32+lift),
            (x+lx+1, y+37+lift)
        ], DARK_BROWN, 3)

        box(x+lx-2, y+36+lift, 5, 2, BLACK)

    # White belly
    box(x+25, y+21, 13, 3, (220, 180, 135))

# ---------------- REINS ----------------
def draw_reins(x, y):

    draw_line([
        (x+53, y+94),
        (x+74, y+90),
        (x+92, y+91),
        (x+112, y+95)
    ], GOLD, 1)

    draw_line([
        (x+53, y+96),
        (x+75, y+93),
        (x+95, y+94)
    ], RED, 1)

# ---------------- SNOW ----------------
snow = []

for i in range(90):
    snow.append([
        random.randint(0, GW),
        random.randint(0, GH),
        random.uniform(0.4, 1.7)
    ])

def draw_snow():
    for flake in snow:
        px(flake[0], flake[1], WHITE)
        flake[1] += flake[2]

        if flake[1] > GH:
            flake[1] = 0
            flake[0] = random.randint(0, GW)

# ---------------- FIREWORKS ----------------
fireworks = []

def create_firework():
    x = random.randint(25, 220)
    y = random.randint(65, 160)

    color = random.choice([
        RED, GOLD, WHITE,
        (50, 180, 255),
        (255, 75, 180),
        GREEN
    ])

    for i in range(28):
        angle = math.pi * 2 * i / 28
        speed = random.uniform(0.4, 1.4)

        fireworks.append([
            x, y,
            math.cos(angle)*speed,
            math.sin(angle)*speed,
            color, 35
        ])

def draw_fireworks():
    for f in fireworks[:]:

        x, y, vx, vy, color, life = f

        px(x, y, color, 2)

        f[0] += vx
        f[1] += vy
        f[5] -= 1

        if f[5] <= 0:
            fireworks.remove(f)

# ---------------- TEXT ----------------
def draw_text(frame):

    font = pygame.font.SysFont("Courier New", 9, bold=True)

    if frame > 180:
        title = font.render(
            "MERRY CHRISTMAS 2026",
            False, GOLD
        )

        canvas.blit(title, (67, 290))

# ---------------- MAIN ANIMATION ----------------
frame = 0
firework_timer = 0
santa_x = 28

running = True

while running:

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    frame += 1

    canvas.fill(BLACK)

    # Background
    draw_stars(frame)
    draw_moon(frame)

    # Fireworks
    firework_timer += 1

    if firework_timer > 85:
        create_firework()
        firework_timer = 0

    draw_fireworks()

    # Santa and sleigh
    draw_sleigh(santa_x, 75)
    draw_santa(santa_x, 75, frame)

    # Reindeer
    draw_reindeer(santa_x + 105, 84, frame)

    # Reins
    draw_reins(santa_x, 75)

    # Movement
    santa_x += 0.22

    if santa_x > 48:
        santa_x = 28

    # Snow
    draw_snow()

    # Mountains
    draw_mountains()

    # Christmas greeting
    draw_text(frame)

    # Pixel scale
    scaled = pygame.transform.scale(canvas, (W, H))
    screen.blit(scaled, (0, 0))

    pygame.display.flip()
    clock.tick(30)

pygame.quit()
sys.exit()
