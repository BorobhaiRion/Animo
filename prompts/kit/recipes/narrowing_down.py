"""How many visitors of a shop buy something? | funnel stages shrink hiring sales applicants conversion filter fewer steps numbers"""
# 1. Many at the start
# 2. Fewer at each stage
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("From visitor to buyer")
        stages = [("1000 people visit the shop.", 1000, BLUE), ("300 of them look at a product.", 300, YELLOW), ("60 of them buy it.", 60, GREEN)]
        bands = VGroup()
        for _, count, color in stages:
            band = Rectangle(width=6 * (count / 1000) ** 0.5, height=0.95, color=color, fill_opacity=0.9, stroke_width=0)
            bands.add(band)
        bands.arrange(DOWN, buff=0.5)
        fit_main(bands)
        for band, (sentence, count, color) in zip(bands, stages):
            self.play(GrowFromCenter(band), FadeIn(inside(band, str(count), color=BLACK)))
            self.say(sentence)
        self.say("Only 6 of 100 visitors buy something.")
        self.highlight(bands[1])
        self.say("Most people leave at the first step.")
