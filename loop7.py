import turtle 
import colorsys
import time

screen = turtle.Screen()
screen.setup(900,900)
screen.bgcolor("#080816")
screen.title("CODEXA | Python Spiral Art")
screen.tracer(0)

pen = turtle.Turtle()
pen.speed=(0)
pen.pensize(2)

for i in range (360):
    color = colorsys.hsv_to_rgb(i / 360 , 1,1)
    pen.pencolor(color)
    pen.forward(i*0.7)
    pen.right(59)
    
    if i%3==0:
        screen.update()
        time.sleep(0.01)
    
screen.update()
turtle.done()
