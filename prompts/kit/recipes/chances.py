"""What is the chance of getting two heads with two coins? | probability chance dice coin random outcomes count likely cards game"""
# 1. List all outcomes
# 2. Mark the ones we want
# 3. Divide
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Two heads in a row?")
        outcomes = ["Heads, heads", "Heads, tails", "Tails, heads", "Tails, tails"]
        cells = VGroup(*[box(o, BLUE, width=3.2, size=30) for o in outcomes]).arrange_in_grid(cols=2, buff=0.4)
        self.show(cells)
        self.say("Two coins can land in 4 equally likely ways.")
        self.play(cells[0].animate.set_fill(GREEN, 0.9))
        self.say("Only one of them has two heads.")
        self.show(formula("P", "=", r"\frac{1}{4}", "=", r"25\%"))
        self.say("So the chance is one in four.")
