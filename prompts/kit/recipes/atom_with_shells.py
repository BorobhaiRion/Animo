"""What does a sodium atom look like inside? | atom electron nucleus proton neutron shell element carbon oxygen hydrogen iron gold orbit"""
# 1. The nucleus in the middle
# 2. Electrons on shells around it
# 3. The outer electron does the chemistry
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Inside a sodium atom")
        sodium = fit_main(atom("sodium"))
        self.play(FadeIn(sodium.nucleus))
        self.say(f"The nucleus has {sodium.protons} protons and {sodium.neutrons} neutrons.")
        self.play(FadeIn(sodium.shells), FadeIn(sodium.electrons))
        self.say(f"Around it are {sodium.electron_count} electrons on {len(sodium.per_shell)} shells.")
        self.play(spin(sodium))
        self.highlight(sodium.electrons[-1])
        self.say(f"The outer shell has {sodium.per_shell[-1]} electron. It takes part in reactions.")
