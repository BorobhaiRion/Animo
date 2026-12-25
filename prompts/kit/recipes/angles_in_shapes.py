"""Why do the angles of a square add up to 360 degrees? | angle triangle sum 180 degrees geometry polygon proof straight line corner"""
# 1. Mark the angles
# 2. Tear off the corners
# 3. Put them together
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Four corners make a full turn")
        square = Square(3, color=WHITE)
        self.show(square, "left")
        self.say("A square has four equal corners.")
        colors = [BLUE, YELLOW, GREEN, RED]
        r = square.width * 0.25
        corners = VGroup(*[Sector(radius=r, start_angle=i * PI / 2 + PI, angle=PI / 2, color=c, fill_opacity=1).shift(v)
                           for i, (c, v) in enumerate(zip(colors, square.get_vertices()))])
        self.play(FadeIn(corners))
        self.say("Tear off the corners and put them together.")
        goal = fit_side(Circle(radius=1.4, color=GRAY), "right")
        moves = [Sector(radius=goal.width / 2, start_angle=i * PI / 2, angle=PI / 2, color=c, fill_opacity=1).shift(goal.get_center())
                 for i, c in enumerate(colors)]
        self.play(*[ReplacementTransform(k.copy(), m) for k, m in zip(corners, moves)], run_time=2)
        self.say("They fill a full turn: 360 degrees.")
