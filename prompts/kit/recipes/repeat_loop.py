"""How does a traffic light work? | cycle repeat loop stages phases circle again routine habit technique water life"""
# 1. The stages in a ring
# 2. Go through them one by one
# 3. Then it starts again
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("A traffic light repeats")
        ring = self.show(cycle(["Green: go", "Yellow: slow down", "Red: stop"], icons=["green circle", "yellow circle", "red circle"]))
        for stage, sentence in zip(ring.boxes, ["Green lets the cars drive.", "Yellow warns that red is next.", "Red makes the cars wait."]):
            self.say(sentence)
            self.highlight(stage)
        self.say("After red it turns green again.")
        self.highlight(ring.boxes[0])
