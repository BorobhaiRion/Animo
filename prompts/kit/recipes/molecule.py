"""What is carbon dioxide made of? | molecule atom bond chemistry water oxygen hydrogen carbon electron compound formula"""
# 1. One carbon atom in the middle
# 2. An oxygen atom on each side
# 3. The formula counts the atoms
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Carbon dioxide")
        carbon = ball("C", 0.75, BLUE, size=40)
        o1, o2 = ball("O", 0.65, RED, size=40).shift(LEFT * 2.6), ball("O", 0.65, RED, size=40).shift(RIGHT * 2.6)
        bonds = VGroup(*[Line(a.get_center() + UP * d, b.get_center() + UP * d, color=WHITE)
                         for a, b in ((o1, carbon), (carbon, o2)) for d in (0.12, -0.12)])
        fit_main(VGroup(bonds, carbon, o1, o2), 0.8)
        self.play(FadeIn(carbon))
        self.say("In the middle is one carbon atom.")
        self.play(FadeIn(bonds), FadeIn(o1, shift=RIGHT), FadeIn(o2, shift=LEFT))
        self.add(carbon, o1, o2)
        self.say("Two oxygen atoms are bonded to it.")
        f = self.show(formula(r"\text{CO}_2"))
        self.say("The small 2 counts the oxygen atoms.")
