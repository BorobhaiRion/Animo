"""Tom explains why plants need sun. | person teacher stick figure me my face head photo explain show point teach present tell student class talk"""
# 1. Tom stands next to the picture
# 2. He points at each part
# 3. He sums it up
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Why plants need sun")
        tom = self.show(stick_figure("Tom"), "left")
        chain = self.show(VGroup(box("Sunlight", YELLOW), box("Sugar", WHITE), box("Growth", GREEN)).arrange(DOWN, buff=0.4), "right")
        self.play(point_at(tom, chain[0]))
        self.talk(tom, "Leaves catch the light.")
        self.highlight(chain[0])
        self.talk(tom, "They turn it into sugar.")
        self.highlight(chain[1])
        self.talk(tom, "The plant uses it to grow!")
        self.highlight(chain[2])
        self.play(jump(tom))
