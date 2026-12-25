"""How fast is something changing at one moment? | derivative slope tangent line curve calculus rate change speed instantaneous"""
# 1. A curve can be steep or flat
# 2. A touching line shows the steepness
# 3. The slope of that line is the derivative
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Steepness at one point")
        g = self.show(graph(lambda x: 0.5 * x**2, x_range=(-3, 3), x_label="x", y_label="y"))
        self.say("This curve is steep at the sides and flat in the middle.")
        x = ValueTracker(-2.5)
        dot = always_redraw(lambda: g.dot(x.get_value()))
        line = always_redraw(lambda: g.tangent(x.get_value(), length=3))
        self.play(FadeIn(dot), FadeIn(line))
        self.say("A line that just touches the curve shows how steep it is.")
        self.play(x.animate.set_value(0), run_time=2.5)
        self.say("Here the line is flat, so the slope is zero.")
        self.play(x.animate.set_value(2.5), run_time=2.5)
        self.show(formula(r"\text{derivative}", "=", r"\text{slope of the tangent}"))
        self.say("The derivative is the slope at each point.")
