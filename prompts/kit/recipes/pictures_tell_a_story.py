"""How do bees help flowers? | nature animal insect food chain pollination body health sick medicine doctor weather farm why happens helps protects story"""
# 1. A bee looks for food
# 2. It carries pollen to the next flower
# 3. The flower can make seeds
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Bees and flowers")
        first, second = icon("flower", 2, "First flower"), icon("flower", 2, "Second flower")
        self.show(VGroup(first, second).arrange(RIGHT, buff=4))
        bee = icon("bee", 1).next_to(first, UP, buff=0.1)
        self.play(FadeIn(bee, shift=RIGHT))
        self.say("A bee visits a flower to drink nectar.")
        pollen = VGroup(*[Dot(radius=0.07, color=YELLOW).move_to(bee.get_bottom() + RIGHT * (0.2 * i - 0.2)) for i in range(3)])
        self.play(FadeIn(pollen))
        self.say("Yellow pollen sticks to its body.")
        self.play(VGroup(bee, pollen).animate.next_to(second, UP, buff=0.1), run_time=2)
        self.say("It carries the pollen to the next flower.")
        self.show(steps(["Pollen", "Seeds", "New flowers"], icons=["flower", "seeds", "tulip"]))
        self.say("Now the flower can make seeds, and new flowers grow.")
