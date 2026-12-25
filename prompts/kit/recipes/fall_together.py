"""Do heavy things fall faster on the Moon? | gravity fall drop vacuum mass heavy light feather hammer weight air"""
# 1. Two things at the same height
# 2. Without air they fall together
# 3. Heavier means more pull, but also harder to speed up
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("A race on the Moon")
        ground = Line(LEFT * 4, RIGHT * 4, color=GRAY).shift(DOWN * 2)
        hammer = ball("Hammer", 0.5, RED).move_to([-1.8, 1.6, 0])
        feather = ball("Feather", 0.3, BLUE).move_to([1.8, 1.6, 0])
        self.show(VGroup(ground, hammer, feather))
        self.say("There is no air on the Moon.")
        self.play(fall(hammer, ground), fall(feather, ground), run_time=1.5, rate_func=rush_into)
        self.say("Both land at the same time.")
        self.show(compare("Heavy", ["Pulled more", "Harder to speed up"], "Light", ["Pulled less", "Easier to speed up"]))
        self.say("The two effects cancel out exactly.")
