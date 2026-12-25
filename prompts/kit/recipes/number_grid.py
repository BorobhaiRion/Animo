"""Which numbers up to 20 can be divided by 3? | numbers grid prime multiples divisible even odd table pattern count sieve factors"""
# 1. All numbers in a grid
# 2. Test each number
# 3. Highlight the ones that fit
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Multiples of 3")
        cells = VGroup(*[box(str(n), GRAY, width=1.0) for n in range(1, 21)])
        cells.arrange_in_grid(cols=5, buff=0.15)
        self.show(cells)
        self.say("Here are the numbers from 1 to 20.")
        fits = [n for n in range(1, 21) if n % 3 == 0]
        self.play(LaggedStart(*[cells[n - 1].animate.set_fill(GREEN, 0.9) for n in fits], lag_ratio=0.3), run_time=2.5)
        self.say("The green ones can be divided by 3.")
        self.say(f"There are {len(fits)} of them, and each is 3 more than the last.")
