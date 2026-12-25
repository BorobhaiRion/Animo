"""Walk 3 steps east and 2 steps north. Where are you? | vector add addition tip tail arrow coordinates sum grid direction displacement"""
# 1. The first arrow
# 2. The second arrow starts where the first ends
# 3. The direct way is the sum
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Adding two walks")
        plane = NumberPlane(x_range=[-1, 5, 1], y_range=[-1, 4, 1], x_length=7.2, y_length=6)
        self.show(plane)
        at = plane.c2p
        first = Arrow(at(0, 0), at(3, 0), buff=0, color=BLUE)
        second = Arrow(at(3, 0), at(3, 2), buff=0, color=GREEN)
        total = Arrow(at(0, 0), at(3, 2), buff=0, color=YELLOW)
        self.say("First walk 3 steps east.")
        self.play(GrowArrow(first))
        self.say("From there, walk 2 steps north.")
        self.play(GrowArrow(second))
        self.say("The yellow arrow is the direct way.")
        self.play(GrowArrow(total))
        self.show(formula("(3, 0)", "+", "(0, 2)", "=", "(3, 2)"))
        self.say("Adding vectors means adding their numbers.")
