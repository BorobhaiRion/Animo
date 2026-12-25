"""When is a taxi cheaper than owning a car? | supply demand graph two lines cross intersection equilibrium price quantity economics market break even cost"""
# 1. The cost of taxi trips goes up quickly
# 2. A car costs a lot at first, then little
# 3. The crossing is where both cost the same
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Taxi or own car?")
        g = self.show(graph(lambda x: x, x_range=(0, 10), y_range=(0, 10), x_label="trips", y_label="cost", color=YELLOW, name="taxi"))
        self.say("Every taxi trip costs the same, so the line goes up quickly.")
        car = g.add_curve(lambda x: 4 + 0.2 * x, color=BLUE, name="own car")
        self.play(Create(car))
        self.say("A car is expensive at first, but each trip is cheap.")
        cross = g.meet(car)
        self.play(FadeIn(cross), Flash(cross, color=WHITE))
        self.say(f"At {cross.x} trips, both have the same cost of {cross.y}.")
        self.say("With more trips than that, your own car wins.")
