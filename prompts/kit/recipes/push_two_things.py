"""Why does a football fly further than a bowling ball? | force mass acceleration push Newton law motion heavy light speed inertia"""
# 1. The same push for a light and a heavy ball
# 2. The light one speeds up more
# 3. Force equals mass times acceleration
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Same push, different motion")
        light, heavy = ball("1 kg", 0.45, YELLOW), ball("4 kg", 0.75, RED)
        light.move_to([-3.7, 1.2, 0])
        heavy.move_to([-3.7, -1.2, 0])
        track = Line(LEFT * 5.5, RIGHT * 5.5, color=GRAY).set_opacity(0.4)
        self.show(VGroup(track, light, heavy))
        self.say("Two balls get exactly the same push.")
        push = VGroup(*[Arrow(LEFT * track.width * 0.09, ORIGIN, color=GREEN, buff=0).next_to(b, LEFT, buff=0.05) for b in (light, heavy)])
        self.play(FadeIn(push))
        self.play(FadeOut(push), light.animate.shift(RIGHT * track.width * 0.64), heavy.animate.shift(RIGHT * track.width * 0.16), run_time=2, rate_func=rush_into)
        self.say("The light ball speeds up four times as much.")
        self.show(formula("F", "=", "m", r"\cdot", "a"))
        self.say("Force is mass times acceleration.")
