"""How far does a car drive if its speed keeps changing? | integral area under curve rectangles sum limit calculus distance approximate exact"""
# 1. The area under the speed curve is the distance
# 2. A few wide rectangles are a rough guess
# 3. Many thin ones are almost exact
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Distance from speed")
        g = self.show(graph(lambda t: 0.25 * t**2 + 1, x_range=(0, 4), y_range=(0, 6), x_label="time", y_label="speed"))
        self.say("The area under this curve is the distance.")
        blocks = lambda step: g.axes.get_riemann_rectangles(g.curve, x_range=[0, 4], dx=step, color=[BLUE, GREEN], fill_opacity=0.6)
        now = blocks(1)
        self.play(FadeIn(now))
        self.say("Four rectangles give a rough guess.")
        for step in (0.5, 0.2, 0.1):
            finer = blocks(step)
            self.play(ReplacementTransform(now, finer))
            now = finer
        self.say("Thinner rectangles leave smaller gaps.")
        self.show(formula(r"\int_0^4", r"\left(\tfrac{t^2}{4} + 1\right)", "dt", r"\approx", "9.3"))
        self.say("Infinitely thin ones give the exact answer.")
