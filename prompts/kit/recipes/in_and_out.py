"""How does a car engine turn fuel into motion? | process input output energy transform plant photosynthesis machine reaction makes produces converts"""
# 1. Things that go in
# 2. What happens in the middle
# 3. Things that come out
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Inside a car engine")
        engine = fit_main(machine(["Fuel", "Air"], "Engine", ["Motion", "Exhaust gas"], icons=["fuel", "wind", "car", "smoke"]))
        self.play(FadeIn(engine.middle))
        self.say("An engine burns fuel to make the car move.")
        self.play(FadeIn(engine.inputs), FadeIn(engine.arrows_in))
        self.say("Fuel and air go in.")
        self.highlight(engine.middle)
        self.play(FadeIn(engine.arrows_out), FadeIn(engine.outputs))
        self.say("Motion and exhaust gas come out.")
