import turtle
import math
import time

screen = turtle.Screen()
screen.setup(800, 800)
screen.bgcolor("black")
screen.title("Animated Heart")
screen.colormode(1.0)
screen.tracer(0)

t = turtle.Turtle()
t.hideturtle()
t.speed(0)
t.pensize(1.2)

def heart_x(angle):
    return 16 * (math.sin(angle) ** 3)

def heart_y(angle):
    return (
        13 * math.cos(angle)
        - 5 * math.cos(2 * angle)
        - 2 * math.cos(3 * angle)
        - math.cos(4 * angle)
    )

N = 240
outer_scale = 20
inner_scale = 3.5
steps = 25

outer_color = (1.0, 0.45, 0.65)
inner_color = (0.25, 0.02, 0.12)

def gradient_color(a, b, factor):
    return (
        a[0] + (b[0] - a[0]) * factor,
        a[1] + (b[1] - a[1]) * factor,
        a[2] + (b[2] - a[2]) * factor
    )

for i in range(N):
    angle = 2 * math.pi * i / N

    x = heart_x(angle)
    y = heart_y(angle)

    start_x = x * outer_scale
    start_y = y * outer_scale

    end_x = x * inner_scale
    end_y = y * inner_scale

    t.penup()
    t.goto(start_x, start_y)
    t.pendown()

    for j in range(steps + 1):
        factor = j / steps

        color = gradient_color(
            outer_color,
            inner_color,
            factor
        )

        px = start_x + (end_x - start_x) * factor
        py = start_y + (end_y - start_y) * factor

        t.pencolor(color)
        t.goto(px, py)

    screen.update()
    time.sleep(0.035)

screen.update()
turtle.done()