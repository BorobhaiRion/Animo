"""Downloads went from 300 in May to 900 in August. | grew growth increase decrease january february march april june july month week sales revenue"""
# 1. The first number
# 2. The last number is much bigger
# 3. How many times bigger
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Our downloads")
        chart = fit_main(bars({"May": 300, "August": 900}, highlight="August"))
        self.play(FadeIn(chart.base), FadeIn(chart.names))
        self.play(GrowFromEdge(chart[0], DOWN), FadeIn(chart.amounts[0]))
        self.say("In May we had 300 downloads.")
        self.play(GrowFromEdge(chart[1], DOWN), FadeIn(chart.amounts[1]))
        self.say("In August it was 900.")
        self.show(formula(r"900 \div 300", "=", "3"))
        self.say("That is three times as many.")
