"""How tall are most people? | normal distribution bell curve average mean standard deviation statistics probability percent typical data"""
# 1. Most values are near the average
# 2. Two thirds lie close to it
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Most people are average")
        g = self.show(graph(lambda x: exp(-((x - 170) / 7) ** 2 / 2), x_range=(145, 195), y_range=(0, 1.1), x_label="cm"))
        self.say("In this group the average height is 170 cm.")
        self.say("Very short and very tall people are rare.")
        middle = g.axes.get_area(g.curve, x_range=(163, 177), color=YELLOW, opacity=0.6)
        self.play(FadeIn(middle))
        self.play(FadeIn(inside(middle, "68%", color=WHITE)))
        self.say("About 68 percent are between 163 and 177 cm.")
        self.say("Statisticians call this one standard deviation.")
