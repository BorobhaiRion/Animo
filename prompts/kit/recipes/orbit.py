"""How do the moons of Mars move? | orbit planet sun moon earth solar system space rotate around gravity astronomy"""
# 1. The planet is in the middle
# 2. A near moon goes around quickly
# 3. A far moon needs longer
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("The two moons of Mars")
        mars = ball("Mars", 0.6, RED)
        paths = VGroup(Circle(1.1, color=GRAY), Circle(2.1, color=GRAY)).set_stroke(width=2, opacity=0.6)
        near = Dot(UP * 1.1, radius=0.12, color=YELLOW)
        far = Dot(RIGHT * 2.1, radius=0.12, color=BLUE)
        self.show(VGroup(paths, mars, near, far))
        names = VGroup(label(near, "Phobos", UP), label(far, "Deimos", RIGHT))
        self.play(FadeIn(names))
        self.say("Mars has two small moons.")
        self.play(FadeOut(names))
        center = mars.disc.get_center()
        self.play(Rotate(near, 4 * TAU, about_point=center), Rotate(far, TAU, about_point=center), run_time=6, rate_func=linear)
        self.say("Phobos is close and circles Mars about three times a day.")
        self.say("Deimos is further away and needs about 30 hours.")
