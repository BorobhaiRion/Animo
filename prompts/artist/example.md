Draw: a lighthouse with red stripes on a rock
```python
def drawing():
    rock = Polygon([-3, -3, 0], [-2, -1.6, 0], [2, -1.5, 0], [3.2, -3, 0], color=GRAY, fill_opacity=1)
    tower = Polygon([-1, -1.6, 0], [-0.6, 1.8, 0], [0.6, 1.8, 0], [1, -1.6, 0], color=WHITE, fill_opacity=1)
    low = Polygon([-0.9, -0.8, 0], [-0.82, 0, 0], [0.82, 0, 0], [0.9, -0.8, 0], color=RED, fill_opacity=1)
    high = Polygon([-0.73, 0.7, 0], [-0.66, 1.3, 0], [0.66, 1.3, 0], [0.73, 0.7, 0], color=RED, fill_opacity=1)
    deck = Rectangle(width=1.7, height=0.2, color=NAVY, fill_opacity=1).move_to([0, 1.9, 0])
    lamp = Rectangle(width=0.8, height=0.7, color=YELLOW, fill_opacity=1).move_to([0, 2.35, 0])
    roof = Polygon([-0.6, 2.7, 0], [0, 3.1, 0], [0.6, 2.7, 0], color=RED, fill_opacity=1)
    return VGroup(rock, tower, low, high, deck, lamp, roof)
```
Draw: a cell with a nucleus and small parts
```python
def drawing():
    skin = Ellipse(width=9, height=5.6, color=PINK, fill_opacity=1)
    inside = Ellipse(width=8.5, height=5.1, color=BEIGE, fill_opacity=1)
    nucleus = Circle(radius=1.15, color=PURPLE, fill_opacity=1).move_to([-0.8, 0.2, 0])
    core = Circle(radius=0.45, color=NAVY, fill_opacity=1).move_to([-0.6, 0.4, 0])
    parts = VGroup(*[Ellipse(width=1.1, height=0.5, color=ORANGE, fill_opacity=1).rotate(a).move_to([x, y, 0]) for x, y, a in [(2.2, 1.2, 0.5), (2.4, -1, -0.6), (-2.9, -1, 0.9)]])
    dots = VGroup(*[Dot([x, y, 0], radius=0.12, color=GREEN) for x, y in [(0.9, -1.6), (1.2, 0.3), (-2.6, 1.2), (0.6, 1.7), (3.2, 0.2)]])
    return VGroup(skin, inside, nucleus, core, parts, dots)
```
