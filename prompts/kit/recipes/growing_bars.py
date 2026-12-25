"""A tree grows 50 percent every year from 2 metres. | growth percent interest money savings year compound bar chart increase over time"""
# 1. Start with the first value
# 2. Each year adds a percentage of the new value
# 3. So the steps get bigger
from clawkit import *

class Video(ClawScene):
    def construct(self):
        self.title("Growing 50% every year")
        self.say("The tree starts at 2 metres.")
        heights = {f"Year {n}": round(2 * 1.5**n, 1) for n in range(6)}
        chart = fit_main(bars(heights, highlight="Year 5", unit=" m"))
        self.play(FadeIn(chart.base), FadeIn(chart.names))
        for column, amount in zip(chart.columns, chart.amounts):
            self.play(GrowFromEdge(column, DOWN), FadeIn(amount), run_time=0.8)
        self.say("Every year adds half of the current height.")
        self.show(formula("2", r"\cdot", "1.5^5", r"\approx", "15.2"))
        self.say("After 5 years it is about 15 metres tall.")
