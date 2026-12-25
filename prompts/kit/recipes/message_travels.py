"""How does a letter travel through the post? | send message email internet network server travel path delivery package data route"""
# 1. The letter starts at the sender
# 2. It passes a sorting office
# 3. It reaches the receiver
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("The journey of a letter")
        stops = steps(["You", "Post office", "Sorting center", "Your friend"])
        self.show(stops)
        letter = Square(0.35, color=YELLOW, fill_opacity=1).next_to(stops.boxes[0], stops.side, buff=0.1)
        self.play(FadeIn(letter))
        texts = ["The post office collects your letter.", "The sorting center reads the address.", "A carrier brings it to your friend."]
        for stop, sentence in zip(stops.boxes[1:], texts):
            self.play(letter.animate.next_to(stop, stops.side, buff=0.1), run_time=1.2)
            self.highlight(stop)
            self.say(sentence)
