"""A short history of the telephone. | timeline history years dates events milestones company startup story order past"""
# 1. Show the events in order
# 2. Go through them one by one
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("The telephone")
        line = fit_main(timeline([("1876", "First call"), ("1973", "First mobile phone"), ("2007", "First iPhone")]))
        self.play(Create(line.line))
        for event, sentence in zip(line.events, ["Alexander Graham Bell makes the first call.", "The first mobile phone weighs over a kilo.", "The iPhone brings the internet to your pocket."]):
            self.play(FadeIn(event, shift=UP * 0.2))
            self.say(sentence)
