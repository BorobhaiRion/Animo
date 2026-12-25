"""How can we turn a round shape into a flat one to measure it? | circle area slices sectors rearrange pi radius rectangle circumference pizza"""
# 1. Cut a circle into equal slices
# 2. Place the slices up and down in a row
# 3. The row is almost a rectangle, half the edge long and one radius high
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Measuring a circle")
        n, r = 16, 1.6
        slices = VGroup(*[AnnularSector(inner_radius=0, outer_radius=r, angle=TAU / n, start_angle=i * TAU / n,
                                        color=BLUE if i % 2 else YELLOW, fill_opacity=1, stroke_width=1) for i in range(n)])
        self.show(slices)
        self.say("Cut the circle into equal slices.")
        w = 2 * slices.width / 2 * sin(PI / n)
        moves = []
        for i, s in enumerate(slices):
            up = i % 2 == 0
            goal = s.copy().rotate((PI / 2 if up else -PI / 2) - (i + 0.5) * TAU / n, about_point=slices.get_center())
            moves.append(s.animate.become(goal.move_to([(i - (n - 1) / 2) * w / 2, 0, 0])))
        self.play(*moves, run_time=3)
        self.say("Put them side by side, pointing up and down.")
        self.play(FadeIn(label(slices, "half of the edge", DOWN)), FadeIn(label(slices, "radius", RIGHT)))
        self.say("This is almost a rectangle.")
        self.show(formula("A", "=", r"\pi r", r"\cdot", "r", "=", r"\pi r^2"))
        self.say("Half of the edge times the radius gives the area.")
