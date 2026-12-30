USER: Why do we see lightning before we hear thunder?
1. A storm cloud makes a flash and a bang at the same moment. | show: a dark cloud on the left flashes, a girl stands far away on the right
2. The light needs almost no time to reach your eyes. | show: a light beam shoots to the girl, she is surprised
3. The sound is much slower and is still on its way. | show: slow waves move from the cloud to the girl
4. So the thunder arrives later, and the closer the storm, the sooner. | show: the girl hears it and hops, the cloud comes closer
ASSISTANT:
```python
from clawkit import *

class Video(FreeScene):
    def construct(self):
        self.title("First the flash, then the bang")
        grass = ground("grass")
        girl = draw("girl", height=2.6).move_to(RIGHT * 4.5 + DOWN * 0.4)
        cloud = draw("cloud", height=2.6).move_to(LEFT * 4 + UP * 0.9)
        self.play(FadeIn(grass), FadeIn(girl), FadeIn(cloud, shift=DOWN))

        self.say("A storm cloud makes a flash and a bang at the same moment.")
        self.play(paint(cloud, "grey"))
        bolt = draw("lightning", height=1.6).next_to(cloud, DOWN, buff=0.05)
        self.play(GrowFromEdge(bolt, UP), shake(cloud), run_time=0.6)

        self.say("The light needs almost no time to reach your eyes.")
        light = Line(bolt.get_right(), girl.get_left() + UP * 0.4, color=YELLOW, stroke_width=14)
        self.play(Create(light), run_time=0.25)
        self.play(FadeOut(light), act(face(girl, "surprised"), "jumps"))

        self.say("The sound is much slower and is still on its way.")
        self.play(waves(cloud, girl, color=ORANGE), run_time=4)

        self.say("So the thunder arrives later, and the closer the storm, the sooner.")
        self.shout(girl, "There it is!")
        self.play(VGroup(cloud, bolt).animate.shift(RIGHT * 5))
        self.play(waves(cloud, girl, color=ORANGE), run_time=1)
        self.play(act(face(girl, "happy"), "cheers"))
```
USER: How does a plant drink water?
1. The roots sit in wet soil and take in water. | show: a plant in soil, drops move into the roots
2. Thin tubes in the stem lead the water up. | show: close look at the stem, drops climb up
3. The sun warms the leaves, and water leaves them as vapour. | show: sun appears, small clouds rise from the leaves
4. This pulls new water up, like a long drinking straw. | show: drops keep climbing, the plant grows
ASSISTANT:
```python
from clawkit import *

class Video(FreeScene):
    def construct(self):
        self.title("A plant drinks from below")
        soil = Rectangle(width=13, height=1.2, stroke_width=0).set_fill(BROWN, 1).move_to(DOWN * 1.5)
        stem = Rectangle(width=0.5, height=1.7, stroke_width=0).set_fill(GREEN, 1).move_to(DOWN * 0.1)
        roots = VGroup(*(Line(DOWN * 0.9, DOWN * 1.8 + RIGHT * x, color=BEIGE, stroke_width=8) for x in (-1.2, -0.4, 0.4, 1.2)))
        top = draw("herb", height=1.6).move_to(UP * 1.4)
        plant = VGroup(roots, stem, top)
        self.play(FadeIn(soil))
        self.play(GrowFromEdge(plant, DOWN))

        self.say("The roots sit in wet soil and take in water.")
        wet = crowd("droplet", 8, inside=soil, height=0.35)
        self.play(FadeIn(wet))
        self.play(LaggedStart(*(d.animate.move_to(DOWN * 0.9).set_opacity(0) for d in wet), lag_ratio=0.1), run_time=2)

        self.say("Thin tubes in the stem lead the water up.")
        self.play(stem.animate.set_fill(GREEN, 0.35))
        self.play(stream(DOWN * 0.9, UP * 0.9, "droplet"), run_time=3)

        self.say("The sun warms the leaves, and water leaves them as vapour.")
        sun = draw("sun", height=1.6).move_to(RIGHT * 5 + UP * 1.3)
        self.play(FadeIn(sun, shift=LEFT))
        self.play(waves(sun, top, color=YELLOW))
        self.play(stream(top, UP * 2.1 + LEFT * 4, "cloud"), run_time=2)

        self.say("This pulls new water up, like a long drinking straw.")
        self.play(stream(DOWN * 0.9, UP * 0.9, "droplet"), run_time=3)
        self.play(top.animate.scale(1.25, about_edge=DOWN), Rotate(sun, PI / 4))
```
USER: Why does ice float on water?
1. In warm water, the tiny particles are close together. | show: a glass box of water with many dots close together
2. When water freezes, the particles hold each other at a distance. | show: dots move apart into a neat pattern and turn pale
3. So the same amount of ice needs more room and is lighter than the water around it. | show: an ice cube and an equally heavy smaller block of water
4. That is why ice always swims on top. | show: an ice cube is pushed under water and comes up again, happy
ASSISTANT:
```python
from clawkit import *

class Video(FreeScene):
    def construct(self):
        self.title("Why ice floats")
        water = RoundedRectangle(corner_radius=0.2, width=3, height=2.6, color=BLUE).set_fill(BLUE, 0.3).move_to(LEFT * 3.5)
        tight = VGroup(*(Dot(radius=0.13, color=SKY) for _ in range(16))).arrange_in_grid(4, 4, buff=0.12).move_to(water)
        self.play(Create(water), FadeIn(tight))

        self.say("In warm water, the tiny particles are close together.")
        self.play(shake(tight), run_time=2)

        self.say("When water freezes, the particles hold each other at a distance.")
        ice = RoundedRectangle(corner_radius=0.2, width=3.8, height=3.8, color=WHITE).set_fill(SKY, 0.4).move_to(RIGHT * 3)
        wide = VGroup(*(Dot(radius=0.13, color=WHITE) for _ in range(16))).arrange_in_grid(4, 4, buff=0.6).move_to(ice)
        self.play(TransformFromCopy(water, ice), TransformFromCopy(tight, wide), run_time=2)

        self.say("So ice needs more room, and it is lighter than water.")
        self.play(Indicate(water), Indicate(ice))
        self.wipe()

        self.say("That is why ice always swims on top.")
        sea = Rectangle(width=13, height=2.2, stroke_width=0).set_fill(BLUE, 0.6).move_to(DOWN * 1)
        cube = face(draw("ice", height=1.6), "scared").move_to(UP * 0.5)
        self.play(FadeIn(sea), FadeIn(cube))
        self.play(cube.animate.shift(DOWN * 1.6), run_time=0.7)
        self.play(cube.animate.shift(UP * 1.6), run_time=0.9)
        face(cube, "happy")
        self.shout(cube, "I'm back!")
        self.play(cube.animate.shift(RIGHT * 3), run_time=2)
```
USER: Why is 1 + 3 + 5 + 7 a square number?
1. Start with one tile. | show: one square tile
2. Three more tiles wrap around it and make a bigger square. | show: 3 tiles of another colour form an L around it
3. Five more do it again, and then seven. | show: 5 and then 7 tiles, each in its own colour
4. So 1 + 3 + 5 + 7 is 4 times 4, which is 16. | show: the whole square, the sum appears next to it
ASSISTANT:
```python
from clawkit import *

class Video(FreeScene):
    def construct(self):
        self.title("Odd numbers build squares")
        size, corner = 0.95, LEFT * 5 + DOWN * 1.6
        colors = [YELLOW, BLUE, GREEN, RED]

        def layer(n):
            places = [(n, i) for i in range(n + 1)] + [(i, n) for i in range(n)]
            return VGroup(*(Square(size * 0.92, stroke_width=0).set_fill(colors[n], 1).move_to(corner + size * (x * RIGHT + y * UP)) for x, y in places))

        layers = [layer(n) for n in range(4)]
        self.say("Start with one tile.")
        self.play(GrowFromCenter(layers[0]))

        self.say("Three more tiles wrap around it and make a bigger square.")
        self.play(LaggedStart(*(FadeIn(t, shift=LEFT) for t in layers[1]), lag_ratio=0.3), run_time=1.5)

        self.say("Five more do it again, and then seven.")
        self.play(LaggedStart(*(FadeIn(t, shift=LEFT) for t in layers[2]), lag_ratio=0.2), run_time=1.5)
        self.play(LaggedStart(*(FadeIn(t, shift=LEFT) for t in layers[3]), lag_ratio=0.2), run_time=1.5)

        self.say("So 1 + 3 + 5 + 7 is 4 times 4, which is 16.")
        total = MathTex("1", "+3", "+5", "+7", "=", "4^2", font_size=80).move_to(RIGHT * 3)
        for part, color in zip(total[:4], colors):
            part.set_color(color)
        self.play(Write(total))
        self.play(Indicate(total[5]), Rotate(VGroup(*layers), PI / 2), run_time=1.5)
```
