"""How does a spam filter learn? | machine learning AI artificial intelligence train examples pattern predict neural network data computer recognize"""
# 1. Show many examples
# 2. The computer finds what they share
# 3. It can judge something new
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("How a spam filter learns")
        examples = stack(box('"Win money now!"', RED, 3.6), box('"Lunch at noon?"', GREEN, 3.6))
        brain = box("Computer", YELLOW, 2.6, size=34)
        answer = box("Rule: money + hurry = spam", BLUE, 3.6)
        fit_main(row(examples, brain, answer, gap=1.6))
        self.play(FadeIn(examples))
        self.say("We show it many emails and say which ones are spam.")
        self.play(FadeIn(brain), *[GrowArrow(connect(e, brain)) for e in examples])
        self.say("It looks for what the bad ones have in common.")
        self.play(GrowArrow(connect(brain, answer)), FadeIn(answer))
        self.say("Now it can judge emails it has never seen.")
