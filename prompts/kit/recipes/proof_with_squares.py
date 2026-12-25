"""Why do the first odd numbers add up to a square? | proof square numbers sum pattern grid visual odd area count"""
# 1. Start with one square
# 2. Each odd number adds an L-shaped layer
# 3. The result is always a bigger square
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Odd numbers make squares")
        layers = VGroup()
        for n in range(4):
            cells = [(n, k) for k in range(n + 1)] + [(k, n) for k in range(n)]
            color = [BLUE, YELLOW, GREEN, RED][n]
            layers.add(VGroup(*[Square(0.9, color=color, fill_opacity=0.8).move_to([x, y, 0]) for x, y in cells]))
        grid = fit_main(layers)
        self.say("Start with one square.")
        self.play(FadeIn(grid[0]))
        self.say("Add 3 more, then 5, then 7.")
        for layer in grid[1:]:
            self.play(LaggedStart(*[GrowFromCenter(c) for c in layer], lag_ratio=0.15), run_time=1.5)
        self.say("Together they fill a square of 4 by 4.")
        self.show(formula("1 + 3 + 5 + 7", "=", "4^2", "=", "16"))
        self.say("Adding odd numbers always gives a square number.")
