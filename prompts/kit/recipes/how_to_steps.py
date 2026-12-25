"""How do you plant a tree in 4 steps? | cook bake tea coffee recipe instructions guide tutorial wash build routine"""
# 1. All steps in order
# 2. Go through them one by one
# 3. A tip at the end
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Plant a tree in 4 steps")
        way = self.show(steps(["Dig a hole", "Put in the tree", "Fill in the soil", "Water it"], icons=["tool", "plant", "tree", "water"]))
        texts = ["Make it twice as wide as the roots.", "Keep the trunk straight.", "Press the soil down gently.", "Give it a full bucket of water."]
        for step, sentence in zip(way, texts):
            self.play(step.animate.set_fill(GREEN, 0.9))
            self.say(sentence)
        self.say("Water it every week in the first summer.")
