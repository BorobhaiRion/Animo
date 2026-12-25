"""What is inside an onion planet like Jupiter? | layers inside earth core mantle crust structure cross section onion planet cell parts atom nucleus electrons shell"""
# 1. Look at a cut through the middle
# 2. Name each layer from outside to inside
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Inside Jupiter")
        layers = [("Gas", 2.3, ORANGE), ("Liquid hydrogen", 1.7, YELLOW), ("Metallic hydrogen", 1.1, RED), ("Core", 0.5, WHITE)]
        rings = VGroup(*[Circle(radius=r, color=c, fill_opacity=1, stroke_width=0) for _, r, c in layers])
        self.show(rings, "left")
        self.say("Imagine cutting the planet in half.")
        names = VGroup(*[box(name, color, width=4.2) for name, _, color in layers]).arrange(DOWN, buff=0.25)
        fit_side(names, "right")
        facts = ["The outside is a thick layer of gas.", "Deeper down, hydrogen becomes liquid.",
                 "Even deeper it behaves like a metal.", "In the middle there may be a solid core."]
        for ring, name, fact in zip(rings, names, facts):
            self.play(FadeIn(name, shift=LEFT * 0.2), Indicate(ring, scale_factor=1.05, color=ring.get_color()))
            self.say(fact)
