
import pygame
import math
import random
import sys

pygame.init()

# =========================================
# WINDOW SETTINGS
# =========================================

WIDTH = 1100
HEIGHT = 800
FPS = 60

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Magical Christmas Night")

clock = pygame.time.Clock()

FONT = pygame.font.SysFont("Georgia", 42, bold=True)
SUB_FONT = pygame.font.SysFont("Arial", 18)

# =========================================
# LOAD REALISTIC SANTA + SLEIGH + REINDEER
# =========================================

try:
    original_sprite = pygame.image.load(
        "santa_reindeer.png"
    ).convert_alpha()

    # Remove transparent empty margins
    bounds = original_sprite.get_bounding_rect(
        min_alpha=8
    )

    if bounds.width > 0 and bounds.height > 0:
        original_sprite = original_sprite.subsurface(
            bounds
        ).copy()

    # Resize while preserving proportions
    target_width = 560

    scale = target_width / original_sprite.get_width()

    target_height = int(
        original_sprite.get_height() * scale
    )

    santa_sprite = pygame.transform.smoothscale(
        original_sprite,
        (target_width, target_height)
    )

except pygame.error as error:
    print("Could not load santa_reindeer.png:", error)
    pygame.quit()
    sys.exit()

# =========================================
# BACKGROUND GRADIENT
# =========================================

def draw_background():

    for y in range(HEIGHT):

        ratio = y / HEIGHT

        r = int(3 + ratio * 12)
        g = int(5 + ratio * 15)
        b = int(20 + ratio * 42)

        pygame.draw.line(
            screen,
            (r, g, b),
            (0, y),
            (WIDTH, y)
        )


# =========================================
# GLOW
# =========================================

def draw_glow(x, y, radius, color):

    surface = pygame.Surface(
        (radius * 4, radius * 4),
        pygame.SRCALPHA
    )

    for i in range(8, 0, -1):

        alpha = 8 + (8 - i) * 7

        pygame.draw.circle(
            surface,
            (*color, alpha),
            (radius * 2, radius * 2),
            int(radius * i / 8)
        )

    screen.blit(
        surface,
        (int(x - radius * 2), int(y - radius * 2))
    )


# =========================================
# STARS
# =========================================

stars = []

for i in range(190):

    stars.append({
        "x": random.randint(0, WIDTH),
        "y": random.randint(0, 610),
        "size": random.randint(1, 3),
        "phase": random.random() * 6.28,
        "speed": random.uniform(0.02, 0.08)
    })


def draw_stars(frame):

    for star in stars:

        brightness = 130 + 125 * abs(
            math.sin(
                frame * star["speed"] + star["phase"]
            )
        )

        color = (
            int(brightness),
            int(brightness),
            255
        )

        pygame.draw.circle(
            screen,
            color,
            (star["x"], star["y"]),
            star["size"]
        )


# =========================================
# MOON
# =========================================

def draw_moon():

    x, y = 850, 145

    draw_glow(x, y, 90, (255, 220, 145))

    pygame.draw.circle(
        screen,
        (255, 240, 205),
        (x, y),
        49
    )

    pygame.draw.circle(
        screen,
        (224, 211, 175),
        (x - 15, y - 12),
        8
    )

    pygame.draw.circle(
        screen,
        (224, 211, 175),
        (x + 17, y + 13),
        10
    )

    pygame.draw.circle(
        screen,
        (230, 216, 183),
        (x + 13, y - 21),
        5
    )


# =========================================
# MOUNTAINS
# =========================================

def draw_mountains():

    points = [(0, 640)]

    for x in range(0, WIDTH + 20, 20):

        y = (
            590
            + math.sin(x * 0.009) * 28
            + math.sin(x * 0.022) * 20
        )

        points.append((x, int(y)))

    points.extend([
        (WIDTH, HEIGHT),
        (0, HEIGHT)
    ])

    pygame.draw.polygon(
        screen,
        (15, 25, 48),
        points
    )

    points2 = [(0, 690)]

    for x in range(0, WIDTH + 20, 20):

        y = (
            650
            + math.sin(x * 0.012 + 2) * 20
            + math.sin(x * 0.03) * 12
        )

        points2.append((x, int(y)))

    points2.extend([
        (WIDTH, HEIGHT),
        (0, HEIGHT)
    ])

    pygame.draw.polygon(
        screen,
        (28, 42, 68),
        points2
    )


# =========================================
# SNOWFALL
# =========================================

snow = []

for i in range(170):

    snow.append({
        "x": random.randint(0, WIDTH),
        "y": random.randint(0, HEIGHT),
        "speed": random.uniform(0.8, 2.8),
        "size": random.randint(1, 3)
    })


def draw_snow():

    for flake in snow:

        flake["y"] += flake["speed"]

        flake["x"] += math.sin(
            flake["y"] * 0.012
        ) * 0.45

        if flake["y"] > HEIGHT:

            flake["y"] = -5
            flake["x"] = random.randint(0, WIDTH)

        pygame.draw.circle(
            screen,
            (230, 238, 255),
            (int(flake["x"]), int(flake["y"])),
            flake["size"]
        )


# =========================================
# FIREWORKS
# =========================================

fireworks = []


def create_firework():

    x = random.randint(100, WIDTH - 100)
    y = random.randint(120, 400)

    color = random.choice([
        (255, 190, 65),
        (255, 80, 120),
        (100, 220, 255),
        (195, 120, 255)
    ])

    for i in range(45):

        angle = 2 * math.pi * i / 45
        speed = random.uniform(1, 3)

        fireworks.append({
            "x": x,
            "y": y,
            "vx": math.cos(angle) * speed,
            "vy": math.sin(angle) * speed,
            "life": 65,
            "color": color
        })


def draw_fireworks():

    for particle in fireworks[:]:

        particle["x"] += particle["vx"]
        particle["y"] += particle["vy"]

        particle["vy"] += 0.025
        particle["life"] -= 1

        if particle["life"] <= 0:
            fireworks.remove(particle)
            continue

        pygame.draw.circle(
            screen,
            particle["color"],
            (
                int(particle["x"]),
                int(particle["y"])
            ),
            2
        )


# =========================================
# GOLDEN MAGIC PARTICLES
# =========================================

particles = []


def create_particles(x, y):

    for i in range(5):

        particles.append({
            "x": x + random.randint(-8, 8),
            "y": y + random.randint(-10, 10),
            "vx": random.uniform(-2.5, -0.5),
            "vy": random.uniform(-1.5, 1.5),
            "life": random.randint(30, 65),
            "size": random.randint(2, 4)
        })


def draw_particles():

    for p in particles[:]:

        p["x"] += p["vx"]
        p["y"] += p["vy"]

        p["life"] -= 1

        if p["life"] <= 0:
            particles.remove(p)
            continue

        pygame.draw.circle(
            screen,
            (255, 200, 55),
            (int(p["x"]), int(p["y"])),
            p["size"]
        )


# =========================================
# CHRISTMAS TEXT
# =========================================

def draw_text(frame):

    pulse = 0.75 + 0.25 * math.sin(frame * 0.04)

    color = (
        255,
        int(205 * pulse),
        100
    )

    title = FONT.render(
        "MERRY CHRISTMAS",
        True,
        color
    )

    screen.blit(
        title,
        title.get_rect(
            center=(WIDTH // 2, 710)
        )
    )

    subtitle = SUB_FONT.render(
        "Wishing You A Magical Christmas Night",
        True,
        (210, 220, 245)
    )

    screen.blit(
        subtitle,
        subtitle.get_rect(
            center=(WIDTH // 2, 755)
        )
    )


# =========================================
# ANIMATION SETTINGS
# =========================================

frame = 0
flight_frame = 0

BOUNCE_DURATION = 240
BOUNCE_COUNT = 4
BOUNCE_HEIGHT = 35

SPRITE_WIDTH = santa_sprite.get_width()
SPRITE_HEIGHT = santa_sprite.get_height()

# =========================================
# MAIN LOOP
# =========================================

running = True

while running:

    clock.tick(FPS)

    frame += 1
    flight_frame += 1

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

    # Background
    draw_background()

    draw_stars(frame)
    draw_moon()

    # Fireworks
    if random.random() < 0.012:
        create_firework()

    draw_fireworks()

    # =====================================
    # FIRST FOUR BOUNCES
    # =====================================

    if flight_frame <= BOUNCE_DURATION:

        progress = flight_frame / BOUNCE_DURATION

        bounce = math.sin(
            progress * math.pi * 2 * BOUNCE_COUNT
        ) * BOUNCE_HEIGHT

        fly_x = 80 + progress * 150

    else:

        # After 4 bounces, fly straight
        bounce = math.sin(frame * 0.025) * 2

        straight_time = flight_frame - BOUNCE_DURATION

        fly_x = 230 + straight_time * 3

    fly_y = 320 + bounce

    # =====================================
    # DRAW REALISTIC SPRITE
    # =====================================

    sprite_rect = santa_sprite.get_rect()

    sprite_rect.x = int(fly_x)
    sprite_rect.y = int(fly_y)

    # Golden glow behind flying team
    draw_glow(
        fly_x + SPRITE_WIDTH * 0.5,
        fly_y + SPRITE_HEIGHT * 0.6,
        75,
        (255, 140, 35)
    )

    screen.blit(
        santa_sprite,
        sprite_rect
    )

    # Particle trail behind sleigh
    if frame % 2 == 0:

        create_particles(
            fly_x + 20,
            fly_y + SPRITE_HEIGHT * 0.75
        )

    draw_particles()

    # Environment
    draw_mountains()
    draw_snow()

    # Greeting
    draw_text(frame)

    # Restart animation after leaving screen
    if fly_x > WIDTH + SPRITE_WIDTH:

        flight_frame = 0

    pygame.display.flip()


pygame.quit()
sys.exit()
