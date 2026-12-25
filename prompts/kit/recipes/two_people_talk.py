"""Mia asks Leo why the sky gets dark. | two people talk conversation dialogue ask answer question friends boss customer meet together stick figure me my friend story"""
# 1. Mia and Leo meet
# 2. Mia asks a question
# 3. Leo answers it
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Why does it get dark?")
        mia, leo = stick_figure("Mia", YELLOW), stick_figure("Leo", GREEN)
        self.show(row(mia, leo, gap=5))
        self.play(wave(mia), wave(leo))
        self.talk(mia, "Why is it dark at night?")
        self.talk(leo, "The Earth turns away from the Sun.")
        self.play(jump(mia))
        self.talk(mia, "So the Sun isn't gone!")
        self.say("On the other side of the Earth it is day.")
