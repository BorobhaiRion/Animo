"""How does a spam filter learn? | machine learning AI artificial intelligence train examples pattern predict neural network data computer recognize"""
# 1. Show many examples
# 2. The computer finds what they share
# 3. It can judge something new
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("How a spam filter learns")
        learn = fit_main(machine(["Win money now!", "Lunch at noon?"], "Computer", ["Money + hurry = spam"]))
        self.play(FadeIn(learn.inputs))
        self.say("We show it many emails and say which ones are spam.")
        self.play(FadeIn(learn.arrows_in), FadeIn(learn.middle))
        self.say("It looks for what the bad ones have in common.")
        self.play(FadeIn(learn.arrows_out), FadeIn(learn.outputs))
        self.say("Now it can judge emails it has never seen.")
