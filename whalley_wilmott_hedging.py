import math
from base_hedger import Hedger

class WhalleyWilmottHedging(Hedger):
    
    def __init__(self, risk_aversion, **kwargs):
        super().__init__(**kwargs)
        self.risk_aversion = risk_aversion
        self.lower_band = None
        self.upper_band = None

    def calculating_bandwidth(self, new_delta, new_gamma, ttm):
        H = ((12 * self.b * math.exp(-self.r * ttm) * (new_gamma ** 2)) / self.risk_aversion) ** 0.25
        H_shares = H * math.sqrt(abs(self.contracts) * self.multiplier) 
        
        target_holdings = -1 * (new_delta * self.contracts * self.multiplier)
        
        lower_band = target_holdings - H_shares
        upper_band = target_holdings + H_shares
        
        return lower_band, upper_band, target_holdings
    
    def process_ticks(self, delta, gamma, ttm):
        self.lower_band, self.upper_band, _ = self.calculating_bandwidth(delta, gamma, ttm)
        
        if self.current_stock_holdings < self.lower_band or self.current_stock_holdings > self.upper_band:
            return self.rehedge(delta)
   
        return 0
        