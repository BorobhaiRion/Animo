"""Where does the electricity in a home go? | pie chart percent share budget money spend costs divide split"""
# 1. All parts of the whole
# 2. The biggest part
# 3. What that means
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Electricity at home")
        chart = self.show(pie({"Heating": 45, "Kitchen": 25, "Lights": 10, "Other": 20}))
        self.say("This circle is all the electricity a home uses.")
        self.highlight(chart[0])
        self.say("Heating needs the biggest part, 45 percent.")
        self.highlight(chart[2])
        self.say("Lights need only 10 percent.")
