USER: What does doubling look like? (16:9 video, about 20 seconds)
ASSISTANT:
```python
# 1. Doubling starts slowly
# 2. Then it grows very fast
# 3. After ten doublings, 1 becomes 1024
from manim import *

class Video(Scene):
    def construct(self):
        title = Text("The power of doubling", font_size=40).to_edge(UP)
        caption = Text("Start with 1 and double it again and again.", font_size=28).to_edge(DOWN)
        self.play(FadeIn(title), FadeIn(caption))
        axes = Axes(x_range=[0, 10, 2], y_range=[0, 1100, 200], x_length=8, y_length=4,
                    axis_config={"include_numbers": True, "font_size": 24})
        curve = axes.plot(lambda x: 2**x, x_range=[0, 10], color=BLUE)
        self.play(Create(axes), Create(curve), run_time=2)
        x = ValueTracker(0)
        dot = Dot(axes.c2p(0, 1), color=YELLOW)
        dot.add_updater(lambda d: d.move_to(axes.c2p(x.get_value(), 2**x.get_value())))
        self.play(FadeIn(dot))
        self.play(x.animate.set_value(6), run_time=2)
        new_caption = Text("Then it shoots up.", font_size=28).to_edge(DOWN)
        self.play(FadeOut(caption), FadeIn(new_caption))
        self.play(x.animate.set_value(10), run_time=2)
        dot.clear_updaters()
        self.play(FadeOut(axes), FadeOut(curve), FadeOut(dot), FadeOut(new_caption))
        result = MathTex("2^{10}", "=", "1024", font_size=72)
        last = Text("After ten doublings, 1 has become 1024.", font_size=28).to_edge(DOWN)
        self.play(Write(result), FadeIn(last))
        self.play(Indicate(result[2], color=YELLOW))
        self.wait(2)
```
USER: How does a lever work? (16:9 video, about 20 seconds)
ASSISTANT:
```python
# 1. A lever turns around a fixed point
# 2. A long arm makes lifting easier
# 3. The rule: force times distance is equal on both sides
from manim import *

class Video(Scene):
    def construct(self):
        title = Text("How a lever works", font_size=40).to_edge(UP)
        caption = Text("A lever is a bar that turns around a fixed point.", font_size=28).to_edge(DOWN)
        beam = Rectangle(width=9, height=0.25, color=BLUE, fill_opacity=1)
        pivot = Triangle(color=YELLOW, fill_opacity=1).scale(0.6).next_to(beam.get_center() + LEFT * 2, DOWN, buff=0.12)
        rock = Square(1.3, color=RED, fill_opacity=1).next_to(beam.get_left() + RIGHT * 0.7, UP, buff=0.12)
        self.play(FadeIn(title), FadeIn(caption), Create(VGroup(beam, pivot, rock)))
        self.wait(2)
        push = Arrow(UP * 1.8, ORIGIN, color=GREEN).next_to(beam.get_right() + LEFT * 0.3, UP, buff=0.1)
        caption2 = Text("A small push on the long arm lifts a heavy rock.", font_size=28).to_edge(DOWN)
        self.play(GrowArrow(push), FadeOut(caption), FadeIn(caption2))
        self.play(Rotate(VGroup(beam, rock, push), -0.2, about_point=pivot.get_top()), run_time=2)
        self.wait(2)
        rule = MathTex(r"F_1 \cdot d_1", "=", r"F_2 \cdot d_2", font_size=64)
        caption3 = Text("Force times distance is the same on both sides.", font_size=28).to_edge(DOWN)
        self.play(FadeOut(VGroup(beam, pivot, rock, push)), FadeOut(caption2))
        self.play(Write(rule), FadeIn(caption3))
        self.wait(2)
```
USER: Why is the area of a triangle half of base times height? (16:9 video, about 20 seconds)
ASSISTANT:
```python
# 1. Start with a triangle
# 2. A turned copy completes a rectangle
# 3. So the triangle is half of base times height
from manim import *

class Video(Scene):
    def construct(self):
        title = Text("Area of a triangle", font_size=40).to_edge(UP)
        caption = Text("How big is this triangle?", font_size=28).to_edge(DOWN)
        half = Polygon(LEFT * 3 + DOWN * 1.5, RIGHT * 3 + DOWN * 1.5, RIGHT * 3 + UP * 1.5, color=BLUE, fill_opacity=0.8)
        self.play(FadeIn(title), FadeIn(caption), Create(half))
        self.wait(2)
        copy = half.copy().set_color(YELLOW)
        caption2 = Text("A turned copy completes a rectangle.", font_size=28).to_edge(DOWN)
        self.play(FadeIn(copy), FadeOut(caption), FadeIn(caption2))
        self.play(Rotate(copy, PI, about_point=half.get_center()), run_time=2)
        base = Text("base", font_size=28).next_to(half, DOWN)
        height = Text("height", font_size=28).next_to(half, RIGHT)
        self.play(FadeIn(base), FadeIn(height))
        self.wait(2)
        rule = MathTex("A", "=", r"\frac{1}{2}", r"\cdot b \cdot h", font_size=72)
        caption3 = Text("The triangle is exactly half of the rectangle.", font_size=28).to_edge(DOWN)
        self.play(FadeOut(VGroup(half, copy, base, height)), FadeOut(caption2))
        self.play(Write(rule), FadeIn(caption3))
        self.wait(2)
```
