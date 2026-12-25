"""Why should you charge your phone to 80 percent? | tip advice safe security password phone short long better why social tiktok reel"""
# 1. The question
# 2. Compare the two choices with numbers
# 3. One clear tip
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Charge to 80%, not 100%")
        self.say("A full battery ages faster.")
        self.show(bars({"Always 100%": 500, "Only 80%": 1000}, highlight="Only 80%", unit=" charges"))
        self.say("Stopping at 80% can double its life.")
        self.show(box("Turn on the charging limit in your settings", YELLOW, width=6, size=40))
        self.say("Your battery will thank you.")
