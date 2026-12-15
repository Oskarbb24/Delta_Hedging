# Delta Hedging with Transaction Costs (Whalley-Wilmott)

This project implements the delta hedging strategy published by Elizabeth Whalley & Paul Wilmott. It only covers the case of fixed transaction costs (Whalley&Wilmott, see References). The strategy is tested in a Monte Carlo backtest and runs live on a paper trading account via the Interactive Brokers TWS API.

## Monte Carlo Backtest
`simulate_gbm.py` creates different stock price paths with a geometric brownian motion (mu = 0.05).
`monte_carlo_backtesting.py` hedges the option along these paths and calculates the mean, standard deviation, average number of trades, VaR_95 and ES_95.
The Whalley&Wilmott hedging strategy is compared with a fixed interval hedging strategy(for example rehedging every day, every two days etc.). The comparison is shown under Results. 

## Live Hedging with Interactive Brokers
`ib_client` establishes a connection to Trader Workstation (TWS) through the official IBKR TWS API. The option itself is bought/sold manually in TWS. The program detects it and automatically adjusts the stock positons to keep it delta neutral.

### Workflow
1. Connect to TWS on port 7497 (paper trading)
2. Read positions with `reqPostions()`
3. Check the option. If there is no option, the program ends. The hedger supports exactly one option contract:
(same underlying, strike, expiry and type ('Call'/'Put'), the position size can be any number of contracts)
4. Create the hedger with the number of contracts and the multiplier received from TWS.
5. Subscribe to market data for the option.
6. On every tick the time to maturity is calculated from the expiry date, Delta and Gamma are passed to the hedger. If the stock position is outside the band, the hedger returns the number of shares needed to move the position back to the centre of the band (to the delta neutral target, rounded to whole shares). After the trade the position is fully delta neutral again.
7. Send a market order for the underlying stock. (While an order is open, all further ticks are ignored).
8. New ticks are processed again once the order is filled, cancelled or rejected.

### Safety Features
- Dry run mode ('dry_run=True'): orders are only printed
- Only one order at a time
- Paper trading port: (7497 by default)
- If the stock holdings reported by IB differ from the hedger's holdings (for example a forced liquidation), a warning is printed
- If the number of option contracts changes, the hedger adapts its target automatically
- If the option position is closed, hedging stops and the remaining stock position is reported


## Code Structure
The hedging strategies are separated from the data source. The abstract class 'Hedger'
('base_hedger.py') contains:

- attributes: 'contracts', 'multiplier', 'b', 'r', 'current_stock_holdings', 'n_trades', 'total_costs'
- `rehedge()`: moves the holdings to the delta-neutral target and counts trades and costs
- abstract method `process_ticks()`: decides whether to rehedge

Each strategy inherits from `base_hedger.py` and only adds what it needs:
- `whalley_wilmott_hedging.py` adds `risk_aversion` and
  `calculating_bandwidth()`; `process_ticks()` rehedges when the holdings leave the band.
- `fixed_interval_hedging.py` adds the interval 'k' and a step
  counter; `process_ticks()` rehedges every k-th step.


## Results

![Efficient Frontier](efficient_frontier_ww_vs_fixed.png)

Evaluated on 10_000 paths, for the same level of risk, Whalley-Wilmott achieves a higher mean of replication errors (which means lower cost), and for the same mean it has lower risk.
As long as the volatility used for pricing the option(and to compute Delta and Gamma) equals the volatility of the simulated paths and there is no option fee, the mean hedging error (or replication error) is approximately -(average number of trades * transaction cost b). With b=1 the mean and the average number of trades are almost equal.

The strategy can also make a profit when implied and realized volatility differ:
For example, a Long Call is bought at an implied volatility of σ_implied = 0.25, but the realized volatility turns out to be σ_realized = 0.5 ('create_gbm_paths' uses the realized volatility). The result is a mean of +945.6 USD, even after transaction costs from an average of 42 trades. Delta hedging a long option means selling after the stock has risen and buying after it has fallen. Because the stock moves much more than priced in, these gains are larger than the option premium paid upfront. A short call would make a loss of similar size in this scenario.


## Installation & Usage
```
pipenv install
pipenv run python monte_carlo_backtesting.py   # backtest and frontier plot
pipenv run python main.py                      # live hedging (TWS must be running)
```

In TWS, enable the API (socket clients) and use port 7497 for paper trading.
Set 'dry_run=False' in 'main.py' to send real orders to the paper account.


## Limitations
- Only one option contract can be hedged at a time
- Only fixed transaction costs are modelled (no bid-ask spread)
- The backtest uses Black-Scholes Greeks and GBM paths without jumps
- No automatic reconnect if the connection to TWS is lost
  

## References
- 'The best hedging strategy' by Elizabeth Whalley and Paul Wilmott: https://users.ox.ac.uk/~ofrcinfo/file_links/mf_papers/1999mf17.pdf
- 'Efficient Analytic Approximation of the Optimal Hedging Strategy for a European Call Option with Transaction Costs' by Valeri I. Zakamouline: https://www.researchgate.net/publication/227624413_Efficient_analytic_approximation_of_the_optimal_hedging_strategy_for_a_European_call_option_with_transaction_costs
- IBKR API Tutorials: ('https://www.youtube.com/watch?v=5VIgYkcL0mo&t=732s') ; ('https://www.youtube.com/watch?v=vTXJ7v8ktis&t=79s')


