"""Is it cheaper to rent or to buy a bike? | compare versus difference pros cons advantages two options better pets products"""
# 1. The two options
# 2. Three points for each
# 3. A short conclusion
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Rent or buy a bike?")
        both = fit_main(compare("Rent", ["No repairs", "Easy to switch", "Costs every month"],
                                "Buy", ["Yours forever", "Pay only once", "You fix it yourself"]))
        self.say("Renting is simple and flexible.")
        self.play(FadeIn(both.left))
        self.say("Buying is cheaper if you ride for years.")
        self.play(FadeIn(both.right))
        self.say("Ride for one summer? Rent. Ride every day? Buy.")
        self.highlight(both.right)
