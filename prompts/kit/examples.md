USER: What does doubling look like? (16:9 video, about 20 seconds)
ASSISTANT:
```python
# 1. Doubling starts slowly
# 2. Then it grows very fast
# 3. After ten doublings, 1 becomes 1024
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("The power of doubling")
        self.say("Start with 1 and double it again and again.")
        g = self.show(graph(lambda x: 2**x, x_range=(0, 10), x_label="doublings"))
        dot = g.dot(0)
        self.play(FadeIn(dot))
        self.say("For a while, not much seems to happen.")
        x = ValueTracker(0)
        dot.add_updater(lambda d: d.move_to(g.point(x.get_value())))
        self.play(x.animate.set_value(6), run_time=2)
        self.say("Then it shoots up.")
        self.play(x.animate.set_value(10), run_time=2)
        dot.clear_updaters()
        f = self.show(formula("2^{10}", "=", "1024"))
        self.say("After ten doublings, 1 has become 1024.")
        self.highlight(f[2])
```
USER: How does a lever work? (16:9 video, about 20 seconds)
ASSISTANT:
```python
# 1. A lever turns around a fixed point
# 2. A long arm makes lifting easier
# 3. The rule: force times distance is equal on both sides
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("How a lever works")
        beam = Rectangle(width=9, height=0.25, fill_color=BLUE, fill_opacity=1, stroke_width=0)
        pivot = Triangle(color=YELLOW, fill_opacity=1).scale(0.6).next_to(beam.get_center() + LEFT * 2, DOWN, buff=0.12)
        rock = Square(1.3, color=RED, fill_opacity=1).next_to(beam.get_left() + RIGHT * 0.7, UP, buff=0.12)
        self.show(VGroup(beam, pivot, rock))
        self.say("A lever is a bar that turns around a fixed point.")
        push = Arrow(UP * 1.8, ORIGIN, color=GREEN).next_to(beam.get_right() + LEFT * 0.3, UP, buff=0.1)
        self.play(GrowArrow(push))
        self.say("A small push on the long arm lifts a heavy rock.")
        self.play(Rotate(VGroup(beam, rock, push), -0.2, about_point=pivot.get_top()), run_time=2)
        self.show(formula(r"F_1 \cdot d_1", "=", r"F_2 \cdot d_2"))
        self.say("Force times distance is the same on both sides.")
```
USER: Why is the area of a triangle half of base times height? (16:9 video, about 20 seconds)
ASSISTANT:
```python
# 1. Start with a triangle
# 2. A turned copy completes a rectangle
# 3. So the triangle is half of base times height
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Area of a triangle")
        half = Polygon(LEFT * 3 + DOWN * 1.5, RIGHT * 3 + DOWN * 1.5, RIGHT * 3 + UP * 1.5, color=BLUE, fill_opacity=0.8)
        self.show(half)
        self.say("How big is this triangle?")
        copy = half.copy().set_color(YELLOW)
        self.play(FadeIn(copy))
        self.play(Rotate(copy, PI, about_point=half.get_center()), run_time=2)
        self.say("A turned copy completes a rectangle.")
        self.play(FadeIn(label(half, "base", DOWN)), FadeIn(label(half, "height", RIGHT)))
        self.say("The rectangle is base times height.")
        self.show(formula("A", "=", r"\frac{1}{2}", r"\cdot b \cdot h"))
        self.say("The triangle is exactly half of it.")
        self.wait(1)
```
