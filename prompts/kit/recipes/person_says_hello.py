"""Ana says hello and tells who she is. | person people stick figure me my face head photo introduce name wave hello hi walk jump happy friend invite birthday welcome dance"""
# 1. Ana walks in
# 2. She waves and introduces herself
# 3. She is happy that you are here
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Meet Ana")
        ana = self.show(stick_figure("Ana"), "left")
        self.play(walk(ana, RIGHT * 3))
        self.play(wave(ana))
        self.talk(ana, "Hi, I'm Ana!")
        self.say("Ana loves the sea.")
        self.talk(ana, "Come and swim with me.")
        self.play(jump(ana))
        self.say("See you at the beach!")
