import turtle as t 
import colorsys
s=t.Screen()
t.title("NIIN KM")
t.bgcolor('black')
t.tracer(3)
m=0.9
t.pensize(0)
def drawing(angle,n):
    t.circle(20+n,100)
    t.left(angle)
    t.circle(20+n,100)
    
t.goto(50,0)
for i in range (130):
    c=colorsys.hsv_to_rgb(m,1,0.99)
    m+=0.003
    t.pencolor(c)
    drawing (50,i)
    drawing (100,i)
    drawing (150,i)
t.done()