"""Why do the two halves of a zip fit together? | DNA base pair strands match adenine thymine cytosine guanine genetics ladder bond partner"""
# 1. Two rows opposite each other
# 2. Each piece has one partner
# 3. So one side tells you the other
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Every tooth has a partner")
        partner = {"Hook": ("Loop", YELLOW, BLUE), "Pin": ("Hole", GREEN, RED)}
        rows = VGroup()
        for left in ("Hook", "Pin", "Pin", "Hook"):
            right, c1, c2 = partner[left]
            pair = VGroup(box(left, c1, 1.7), box(right, c2, 1.7)).arrange(RIGHT, buff=1)
            rows.add(VGroup(pair[0], Line(pair[0].get_right(), pair[1].get_left(), color=WHITE), pair[1]))
        rows.arrange(DOWN, buff=0.2)
        fit_main(rows)
        self.play(LaggedStart(*[FadeIn(r[0], shift=RIGHT * 0.3) for r in rows], lag_ratio=0.3))
        self.say("This is the left side.")
        self.play(LaggedStart(*[FadeIn(VGroup(r[1], r[2]), shift=LEFT * 0.3) for r in rows], lag_ratio=0.3))
        self.say("A hook always meets a loop, and a pin always meets a hole.")
        self.say("If you know one side, you know the other.")
