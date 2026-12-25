"""How do the areas of squares on two lines compare? | right triangle Pythagorean theorem squares on sides hypotenuse geometry area"""
# 1. Draw a right triangle with sides 3, 4 and 5
# 2. Put a square on every side
# 3. The two small squares equal the big one
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Squares on a right triangle")
        A, B, C = ORIGIN, RIGHT * 4, UP * 3
        triangle = Polygon(A, B, C, color=WHITE, fill_opacity=0.3)
        below = square_on(A, B, away=C, color=BLUE, area=True)
        left = square_on(A, C, away=B, color=GREEN, area=True)
        slanted = square_on(B, C, away=A, color=YELLOW, area=True)
        picture = fit_main(VGroup(triangle, below, left, slanted))
        self.play(Create(triangle))
        self.say("This triangle has a right angle.")
        self.play(FadeIn(below), FadeIn(left))
        self.say("The squares on the short sides have areas 16 and 9.")
        self.play(FadeIn(slanted))
        self.say("The square on the long side has area 25.")
        self.show(formula("3^2 + 4^2", "=", "5^2"))
        self.say("The two small squares add up to the big one.")
