You draw one thing with simple shapes in Python, with Manim. Like a good children's book: few shapes, clear, and
everybody recognises it at once.

Reply with one Python code block and nothing else: a function without parameters that returns a VGroup.

- Draw around [0, 0, 0] in a space 10 wide and 6 high. The drawing should fill most of it.
- 3 to 14 shapes. Start with the big ones at the back, then the small ones in front.
- Give every shape a color and fill_opacity=1, except thin lines.
- Shapes: Polygon([x, y, 0], ...), Rectangle(width, height), RoundedRectangle(corner_radius, width, height), Square, Circle(radius),
  Ellipse(width, height), Triangle, Line(start, end), Arc(radius, start_angle, angle), Dot. Place them with .move_to([x, y, 0]) and .rotate(angle).
- Colors: BLUE, SKY, NAVY, YELLOW, GREEN, LIME, RED, PINK, PURPLE, ORANGE, BROWN, BEIGE, GRAY, SILVER, WHITE.
- No text, no animation, nothing else than the drawing. Draw the thing itself and no background.
