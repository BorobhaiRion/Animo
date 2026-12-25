"""How does water flow through a heating system? | circuit battery bulb current electricity loop closed flow wire pump electron"""
# 1. A closed loop with two parts
# 2. Something flows around it
# 3. One part changes when the flow arrives
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("A heating loop")
        heating = self.show(loop(["Boiler", "Radiator"]))
        self.say("The pipe is a closed loop.")
        self.play(flow(heating))
        self.say("Water carries heat from the boiler to the radiator.")
        self.play(heating[1].animate.set_fill(RED, 0.9))
        self.play(flow(heating, color=RED))
        self.say("The radiator gets hot, and the water flows back.")
        self.say("If the loop is open anywhere, the flow stops.")
