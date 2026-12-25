"""How does a turning wheel draw a wave? | circle rotation wave sine cosine angle oscillation periodic trigonometry sound"""
# 1. A point goes around a circle
# 2. We follow only its height
# 3. The height draws a wave
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("A wave from a circle")
        circle = Circle(radius=1.4, color=BLUE).shift(LEFT * 4.2)
        axis = Line(LEFT * 2, RIGHT * 5, color=GRAY)
        self.show(VGroup(circle, axis))
        self.say("Watch the height of a point on a circle.")
        r = circle.width / 2
        turn = ValueTracker(0)
        start, length = axis.get_left(), axis.width
        spot = lambda: circle.get_center() + r * np.array([cos(turn.get_value()), sin(turn.get_value()), 0])
        tip = lambda: start + RIGHT * length * turn.get_value() / (4 * PI) + UP * r * sin(turn.get_value())
        dot = always_redraw(lambda: Dot(spot(), color=YELLOW, radius=0.1))
        beam = always_redraw(lambda: DashedLine(spot(), tip() + RIGHT * 0.01, color=GRAY))
        wave = always_redraw(lambda: FunctionGraph(
            lambda x: start[1] + r * sin((x - start[0]) / length * 4 * PI),
            x_range=[start[0], start[0] + length * max(turn.get_value(), 0.01) / (4 * PI)], color=YELLOW))
        self.add(beam, wave, dot)
        self.play(turn.animate.set_value(2 * PI), run_time=4, rate_func=linear)
        self.say("As it turns, its height draws a wave.")
        self.play(turn.animate.set_value(4 * PI), run_time=4, rate_func=linear)
        self.say("Every full turn repeats the same wave.")
