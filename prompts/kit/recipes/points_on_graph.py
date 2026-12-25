"""Where does a line cross the axis? | graph plot function zero roots intercept axis parabola quadratic equation solve crosses"""
# 1. Draw the graph
# 2. Mark the places where it touches the x axis
# 3. Check one of them with numbers
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Where the graph is zero")
        g = self.show(graph(lambda x: x**2 - x - 2, x_range=(-3, 4), x_label="x", y_label="y"))
        self.say("This is the graph of x squared minus x minus 2.")
        a, b = g.dot(-1), g.dot(2)
        self.play(FadeIn(a), FadeIn(b))
        self.play(FadeIn(label(a, "x = -1", UP)), FadeIn(label(b, "x = 2", UP)))
        self.say("It crosses the x axis at minus 1 and at 2.")
        self.highlight(a)
        self.highlight(b)
        self.show(formula("2^2 - 2 - 2", "=", "0"))
        self.say("Put in 2 and the result is zero.")
