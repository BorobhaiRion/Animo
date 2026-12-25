"""What happens when light hits a mirror? | light ray reflection refraction water glass angle bend normal surface optics"""
# 1. A ray comes in towards the surface
# 2. It leaves at the same angle on the other side
# 3. The dashed line helps to compare the angles
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Light on a mirror")
        glass = Rectangle(width=9, height=0.35, color=BLUE, fill_opacity=0.7).shift(DOWN * 1.7)
        hit = glass.get_top()
        normal = DashedLine(hit, hit + UP * 3.2, color=GRAY)
        self.show(VGroup(glass, normal))
        hit = glass.get_top()
        self.say("The dashed line stands straight on the mirror.")
        ray_in = Arrow(hit + LEFT * 3 + UP * 2.6, hit, color=YELLOW, buff=0)
        self.play(GrowArrow(ray_in))
        self.play(FadeIn(label(ray_in, "light in", UP)))
        ray_out = Arrow(hit, hit + RIGHT * 3 + UP * 2.6, color=YELLOW, buff=0)
        self.play(GrowArrow(ray_out))
        self.play(FadeIn(label(ray_out, "light out", UP)))
        self.say("Light leaves the mirror at the same angle.")
        self.say("That is why you can see yourself.")
