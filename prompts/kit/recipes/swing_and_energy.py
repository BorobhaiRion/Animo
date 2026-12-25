"""Where does a swing move fastest? | pendulum swing energy speed gravity height oscillate motion physics fastest"""
# 1. A swing goes back and forth
# 2. High up it is slow, at the bottom it is fast
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Where is a swing fastest?")
        hook = Dot(UP * 2, color=GRAY)
        rope = Line(UP * 2, DOWN * 1.2, color=WHITE)
        seat = Dot(DOWN * 1.2, radius=0.25, color=YELLOW)
        path = Arc(radius=3.2, start_angle=-PI / 2 - 0.8, angle=1.6, arc_center=UP * 2, color=GRAY).set_stroke(opacity=0.5)
        self.show(VGroup(path, hook, rope, seat))
        swing = VGroup(rope, seat)
        top = hook.get_center()
        self.play(Rotate(swing, -0.8, about_point=top))
        for angle in (1.6, -1.6, 1.6, -1.6):
            self.play(Rotate(swing, angle, about_point=top), run_time=1.3, rate_func=smooth)
        self.say("High up it stops for a moment and turns around.")
        self.play(FadeIn(label(path, "slow", LEFT)), FadeIn(label(path, "slow", RIGHT)))
        self.play(Rotate(swing, 0.8, about_point=top), run_time=1, rate_func=rush_into)
        self.play(FadeIn(label(seat, "fastest", DOWN, color=YELLOW)))
        self.say("At the bottom all its energy is speed.")
