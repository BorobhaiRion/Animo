"""Solve 5x - 4 = 16 step by step. | equation algebra solve unknown both sides isolate x step linear"""
# 1. Start with the equation
# 2. Do the same on both sides
# 3. Check the answer
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Solving an equation")
        eq = self.show(formula("5x - 4", "=", "16"))
        self.say("We want x alone on one side.")
        self.say("Add 4 on both sides.")
        eq = self.change(eq, formula("5x", "=", "20"))
        self.say("Divide both sides by 5.")
        eq = self.change(eq, formula("x", "=", "4"))
        self.highlight(eq)
        self.say("So x is 4.")
        self.show(formula(r"5 \cdot 4 - 4", "=", "16"))
        self.say("Check: 5 times 4 minus 4 is 16.")
