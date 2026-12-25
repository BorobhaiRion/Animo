"""How many visitors of a shop buy something? | funnel stages shrink hiring sales applicants conversion filter fewer steps numbers"""
# 1. Many at the start
# 2. Fewer at each stage
# 3. How many are left
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("From visitor to buyer")
        stages = fit_main(funnel({"Visit the shop": 1000, "Look at a product": 300, "Buy it": 60}))
        for stage, sentence in zip(stages, ["1000 people visit the shop.", "300 of them look at a product.", "60 of them buy it."]):
            self.play(FadeIn(stage, shift=DOWN * 0.3))
            self.say(sentence)
        self.highlight(stages[2])
        self.say("Only 6 of 100 visitors buy something.")
