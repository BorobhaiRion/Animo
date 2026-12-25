"""What are the sine and cosine of 45 degrees? | unit circle sine cosine angle trigonometry degrees radians coordinates triangle"""
# 1. A circle with radius 1
# 2. An angle gives a point
# 3. Its coordinates are cosine and sine
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Sine and cosine of 45°")
        axes = Axes(x_range=[-1.3, 1.3, 1], y_range=[-1.3, 1.3, 1], x_length=6, y_length=6, tips=False)
        circle = Circle(radius=axes.c2p(1, 0)[0], color=GRAY)
        self.show(VGroup(axes, circle), "left")
        self.say("The circle has radius 1.")
        a = 45 * DEGREES
        o, p, foot = axes.c2p(0, 0), axes.c2p(cos(a), sin(a)), axes.c2p(cos(a), 0)
        arm = Line(o, p, color=WHITE)
        self.play(Create(arm), FadeIn(Dot(p, color=YELLOW)))
        across, up = Line(o, foot, color=BLUE, stroke_width=8), Line(foot, p, color=GREEN, stroke_width=8)
        self.play(Create(across), Create(up))
        self.say("Blue is the cosine, green is the sine.")
        f = formula(r"\cos 45^\circ = \tfrac{\sqrt{2}}{2} \approx 0.71 \\ \sin 45^\circ = \tfrac{\sqrt{2}}{2} \approx 0.71")
        self.show(f, "right")
        self.say("At 45 degrees both have the same length.")
