"""What does a shear do to a picture? | matrix linear transformation grid stretch rotate vector basis scale plane algebra"""
# 1. A normal grid with a square
# 2. The matrix moves every point
# 3. The columns tell where the arrows land
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("What this matrix does")
        plane = NumberPlane(x_range=[-4, 4, 1], y_range=[-2, 2, 1], x_length=8, y_length=4)
        unit = Polygon(ORIGIN, RIGHT, RIGHT + UP, UP, color=YELLOW, fill_opacity=0.5)
        a, b = Arrow(ORIGIN, RIGHT, buff=0, color=GREEN), Arrow(ORIGIN, UP, buff=0, color=RED)
        picture = VGroup(plane, unit, a, b)
        self.show(picture, "left")
        m = self.show(formula(r"\begin{bmatrix} 1 & 0.5 \\ 0 & 1 \end{bmatrix}"), "right")
        self.say("The matrix moves every point of the grid.")
        self.play(picture.animate.apply_matrix([[1, 0.5], [0, 1]], about_point=plane.get_center()), run_time=2.5)
        self.say("The square leans over, but its area stays the same.")
        self.highlight(m)
        self.say("Its columns show where the two arrows land.")
