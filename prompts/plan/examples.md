USER: What does doubling look like? (16:9 video, about 20 seconds)
ASSISTANT:
{"title": "The power of doubling", "steps": [
{"do": "say", "text": "Start with 1 and double it again and again."},
{"do": "graph", "function": "2**x", "x_range": [0, 10], "x_label": "doublings"},
{"do": "say", "text": "For a while, not much seems to happen."},
{"do": "slide", "from": 0, "to": 6},
{"do": "say", "text": "Then it shoots up."},
{"do": "slide", "from": 6, "to": 10},
{"do": "formula", "latex": ["2^{10}", "=", "1024"], "highlight": 2},
{"do": "say", "text": "After ten doublings, 1 has become 1024."}]}
USER: How does a lever work? (16:9 video, about 20 seconds)
ASSISTANT:
{"title": "How a lever works", "steps": [
{"do": "draw", "shapes": [
{"id": "bar", "kind": "rectangle", "at": [0, 0], "size": 8, "color": "blue"},
{"id": "point", "kind": "triangle", "at": [-2, -0.7], "size": 1, "color": "yellow"},
{"id": "rock", "kind": "square", "at": [-3.4, 0.8], "size": 1.2, "color": "red", "label": "Rock"},
{"id": "hand", "kind": "circle", "at": [3.5, 1.2], "size": 0.8, "color": "green", "label": "Push"}]},
{"do": "say", "text": "A lever is a bar that turns around a fixed point."},
{"do": "move", "id": "hand", "to": [3.5, 0.6]},
{"do": "move", "id": "rock", "to": [-3.4, 1.3]},
{"do": "say", "text": "A small push on the long arm lifts a heavy rock."},
{"do": "formula", "latex": ["F_1 d_1", "=", "F_2 d_2"]},
{"do": "say", "text": "Force times distance is the same on both sides."}]}
USER: Why do we have day and night? (16:9 video, about 20 seconds)
ASSISTANT:
{"title": "Day and night", "steps": [
{"do": "draw", "shapes": [
{"id": "sun", "kind": "circle", "at": [-4, 0], "size": 2, "color": "yellow", "label": "Sun"},
{"id": "earth", "kind": "circle", "at": [2, 0], "size": 1.4, "color": "blue", "label": "Earth"},
{"id": "city", "kind": "dot", "at": [1.3, 0], "color": "red"}]},
{"do": "arrow", "from": "sun", "to": "earth", "label": "light"},
{"do": "say", "text": "Sunlight only reaches one side of the Earth."},
{"do": "orbit", "id": "city", "around": "earth", "turns": 0.5},
{"do": "say", "text": "The Earth turns, so the city moves into the dark side."},
{"do": "orbit", "id": "city", "around": "earth", "turns": 0.5},
{"do": "say", "text": "After 24 hours it is back where it started."}]}
