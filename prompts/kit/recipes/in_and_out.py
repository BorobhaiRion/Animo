"""How does a car engine turn fuel into motion? | process input output energy transform plant photosynthesis machine reaction makes produces converts"""
# 1. Things that go in
# 2. What happens in the middle
# 3. Things that come out
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Inside a car engine")
        middle = box("Engine", YELLOW, width=2.6, size=34)
        into = stack(box("Fuel", BLUE, 2.4), box("Air", GREEN, 2.4))
        out = stack(box("Motion", RED, 2.4), box("Exhaust gas", PURPLE, 2.4))
        fit_main(row(into, middle, out, gap=2))
        self.play(FadeIn(middle))
        self.say("An engine burns fuel to make the car move.")
        arrows = VGroup(*[connect(thing, middle) for thing in into])
        self.play(FadeIn(into), FadeIn(arrows))
        self.say("Fuel and air go in.")
        self.highlight(middle)
        arrows = VGroup(*[connect(middle, thing) for thing in out])
        self.play(FadeIn(arrows), FadeIn(out))
        self.say("Motion and exhaust gas come out.")
