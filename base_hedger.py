from abc import ABC, abstractmethod

class Hedger(ABC):

    def __init__(self, contracts, b, r, multiplier=100):
        self.contracts = contracts
        self.b = b
        self.r = r
        self.current_stock_holdings = 0
        self.n_trades = 0
        self.total_costs = 0
        self.multiplier = multiplier

    def rehedge(self, new_delta):
        ziel_bestand = -1 * (int(round(new_delta * self.contracts * self.multiplier)))
        differenz = ziel_bestand - self.current_stock_holdings
        
        if differenz > 0:
            self.n_trades += 1
            self.total_costs += self.b
        elif differenz < 0:
            self.n_trades += 1
            self.total_costs += self.b
        else:
            pass
        
        self.current_stock_holdings = ziel_bestand

        return differenz

    @abstractmethod
    def process_ticks(self, delta, gamma, ttm):
        pass