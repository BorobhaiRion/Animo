"""Why are sunsets red? | sky blue light scatter color sunlight atmosphere air sun wavelength rainbow evening"""
# 1. Sunlight is a mix of colors
# 2. Air throws blue light in all directions
# 3. After a long way through air, mostly red is left
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Why sunsets are red")
        sun = ball("Sun", 0.9, YELLOW, size=42).shift(LEFT * 5)
        air = Rectangle(width=4.5, height=3, color=BLUE, fill_opacity=0.15, stroke_width=0)
        eye = ball("You", 0.8, WHITE, size=42).shift(RIGHT * 5)
        fit_main(VGroup(sun, air, eye))
        self.play(FadeIn(sun), FadeIn(eye))
        start, end = sun.get_right(), eye.get_left()
        colors = [RED, ORANGE, YELLOW, GREEN, BLUE]
        rays = VGroup(*[Line(start, air.get_left(), color=c, stroke_width=6).shift(UP * (0.4 - 0.2 * i)) for i, c in enumerate(colors)])
        self.play(Create(rays))
        self.say("Sunlight is a mix of all colors.")
        self.play(FadeIn(air), FadeIn(label(air, "a lot of air", UP)))
        middle = air.get_center()
        thrown = VGroup(*[Arrow(middle, middle + 1.4 * np.array([cos(a), sin(a), 0]), color=BLUE, buff=0.3)
                          for a in np.linspace(0, TAU, 9)[:-1]])
        self.play(LaggedStart(*[GrowArrow(a) for a in thrown], lag_ratio=0.1))
        self.say("Air throws the blue light in all directions.")
        self.play(FadeOut(thrown))
        rest = VGroup(*[Line(air.get_left(), end, color=c, stroke_width=6).shift(UP * (0.2 - 0.2 * i)) for i, c in enumerate([RED, ORANGE])])
        self.play(Create(rest), run_time=1.5)
        self.say("In the evening the way is long, so mostly red arrives.")
