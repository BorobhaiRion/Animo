"""Why is one third the same as two sixths? | fraction equal parts half quarter pieces shaded children compare whole"""
# 1. Two bars of the same size
# 2. Shade one of 3 parts and two of 6 parts
# 3. The shaded parts are equally long
from clawkit import *

def bar(parts, shaded, color):
    cells = VGroup(*[Rectangle(width=6 / parts, height=0.9, color=WHITE, stroke_width=3) for _ in range(parts)])
    cells.arrange(RIGHT, buff=0)
    for cell in cells[:shaded]:
        cell.set_fill(color, 0.9)
    return cells

class Video(ClawScene):
    def construct(self):
        self.title("Same size, different names")
        top, bottom = bar(3, 1, BLUE), bar(6, 2, YELLOW)
        bars_ = VGroup(top, bottom).arrange(DOWN, buff=0.9)
        self.show(bars_)
        self.say("Both bars are equally long.")
        self.play(FadeIn(label(top, "1 of 3 parts", LEFT)), FadeIn(label(bottom, "2 of 6 parts", LEFT)))
        self.say("One bar has 3 parts. The other has 6 smaller parts.")
        self.highlight(top[0])
        self.highlight(bottom[:2])
        self.say("The colored pieces have exactly the same length.")
        self.show(formula(r"\frac{1}{3}", "=", r"\frac{2}{6}"))
        self.say("So one third equals two sixths.")
