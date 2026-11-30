
import pygame
import math
import sys

pygame.init()

WIDTH, HEIGHT = 900, 700
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("NEXORA | 3D Code Art")

clock = pygame.time.Clock()

BG = (10, 10, 28)
PURPLE = (155, 80, 255)
LAVENDER = (205, 165, 255)
WHITE = (245, 235, 255)

font = pygame.font.SysFont("consolas", 24, bold=True)
small_font = pygame.font.SysFont("consolas", 15)

R = 2.0
r = 0.8

CAMERA = 7
SCALE = 330

angle_x = 0
angle_y = 0
angle_z = 0

def rotate(point, ax, ay, az):
    x, y, z = point

    y, z = (
        y * math.cos(ax) - z * math.sin(ax),
        y * math.sin(ax) + z * math.cos(ax)
    )

    x, z = (
        x * math.cos(ay) + z * math.sin(ay),
        -x * math.sin(ay) + z * math.cos(ay)
    )

    x, y = (
        x * math.cos(az) - y * math.sin(az),
        x * math.sin(az) + y * math.cos(az)
    )

    return (x, y, z)

def project(point):
    x, y, z = point
    depth = CAMERA + z

    factor = SCALE / depth

    sx = WIDTH / 2 + x * factor
    sy = HEIGHT / 2 - y * factor

    return (int(sx), int(sy))

def make_donut():
    faces = []

    U_STEPS = 80
    V_STEPS = 32

    for i in range(U_STEPS):
        for j in range(V_STEPS):

            u1 = 2 * math.pi * i / U_STEPS
            u2 = 2 * math.pi * (i + 1) / U_STEPS

            v1 = 2 * math.pi * j / V_STEPS
            v2 = 2 * math.pi * (j + 1) / V_STEPS

            def vertex(u, v):
                return (
                    (R + r * math.cos(v)) * math.cos(u),
                    (R + r * math.cos(v)) * math.sin(u),
                    r * math.sin(v)
                )

            original = [
                vertex(u1, v1),
                vertex(u2, v1),
                vertex(u2, v2),
                vertex(u1, v2)
            ]

            points = [
                rotate(p, angle_x, angle_y, angle_z)
                for p in original
            ]

            p0, p1, p2, p3 = points

            
            a = [p1[k] - p0[k] for k in range(3)]
            b = [p3[k] - p0[k] for k in range(3)]

            normal = (
                a[1] * b[2] - a[2] * b[1],
                a[2] * b[0] - a[0] * b[2],
                a[0] * b[1] - a[1] * b[0]
            )

            length = math.sqrt(sum(n*n for n in normal))

            if length == 0:
                continue

            normal = tuple(n / length for n in normal)

            
            if normal[2] >= 0:
                continue

            
            light = max(
                0,
                normal[0] * 0.3
                + normal[1] * -0.4
                + normal[2] * -1
            )

            intensity = 0.22 + 0.78 * light

            color = (
                int(65 * intensity + 35),
                int(35 * intensity + 15),
                int(125 * intensity + 90)
            )

            depth = sum(p[2] for p in points) / 4

            projected = [project(p) for p in points]

            faces.append((depth, projected, color))

    
    faces.sort(key=lambda item: item[0], reverse=True)

    for depth, polygon, color in faces:
                pygame.draw.polygon(screen, color, polygon)
running = True

while running:

    clock.tick(60)

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False

    screen.fill(BG)

    # Animated rotation
    angle_x += 0.015
    angle_y += 0.025
    angle_z += 0.010

    make_donut()

    # Branding
    title = font.render(
        "N E X O R A",
        True,
        LAVENDER
    )

    subtitle = small_font.render(
        "3D CODE ART  |  PYTHON",
        True,
        WHITE
    )

    screen.blit(
        title,
        (WIDTH // 2 - title.get_width() // 2, 35)
    )

    screen.blit(
        subtitle,
        (WIDTH // 2 - subtitle.get_width() // 2, 75)
    )

    footer = small_font.render(
        "CREATED WITH CODE",
        True,
        PURPLE
    )

    screen.blit(
        footer,
        (WIDTH // 2 - footer.get_width() // 2, HEIGHT - 45)
    )

    pygame.display.flip()

pygame.quit()
sys.exit()