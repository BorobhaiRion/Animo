"""Why do the two halves of a zip fit together? | DNA base pair strands match adenine thymine cytosine guanine genetics ladder bond partner"""
# 1. One side
# 2. Each piece has one partner
# 3. So one side tells you the other
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Every tooth has a partner")
        rows = fit_main(pairs([("Hook", "Loop"), ("Pin", "Hole"), ("Hook", "Loop"), ("Pin", "Hole")]))
        self.play(*[FadeIn(row.left, shift=RIGHT * 0.3) for row in rows])
        self.say("This is the left side.")
        self.play(*[FadeIn(row.link) for row in rows], *[FadeIn(row.right, shift=LEFT * 0.3) for row in rows])
        self.say("A hook always meets a loop, and a pin always meets a hole.")
        self.highlight(rows[0])
        self.say("If you know one side, you know the other.")
