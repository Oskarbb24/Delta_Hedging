from base_hedger import Hedger

class FixedIntervalHedging(Hedger):
    """Black-Scholes-Hedging at fixed time intervals: rehedge on Delta every k steps.""" 

    def __init__(self, k, **kwargs):
        super().__init__(**kwargs)
        self.k = k
        self.steps = 0

    def process_ticks(self, delta, gamma, ttm):
        trade = 0
        if self.steps % self.k == 0:
            trade = self.rehedge(delta)
        self.steps += 1
        return trade