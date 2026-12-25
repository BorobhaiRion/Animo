"""What is the chance of getting two heads with two coins? | probability chance dice coin random outcomes count likely cards game"""
# 1. List all outcomes
# 2. Mark the ones we want
# 3. Divide
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Two heads in a row?")
        grid = self.show(outcomes(["Heads", "Tails"], ["Heads", "Tails"], hit="Heads Heads"))
        self.say(f"Two coins can land in {grid.total} equally likely ways.")
        self.play(grid.hits.animate.set_fill(GREEN, 0.9))
        self.say(f"Only {grid.count} of the {grid.total} has two heads.")
        self.show(grid.formula)
        self.say(f"So the chance is {grid.percent}.")
