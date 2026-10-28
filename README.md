This project implements the delta hedging strategy published by Elizabeth Whalley & Paul Wilomtt. It only covers the case, when transactions costs are fixed (Appendix 1 page 3).

## Monte Carlo Backtest
'simulate_gbm.py' creates different stock prices on the basis of the geometric brownian motion [mu = 0.05].
'monte_carlo_backtesting.py' traverses these paths and calculates mean, standard deviation, average number of trades, VaR_95 and ES_95.
The Whalley&Wilmott hedging strategy gets compared with a fixed intervall hedging strategy(for example rehedging every day, every two days etc.)
Result: 3 Diagramms (Appendix 3) showing the 2 strategys in comparison
(Note: The Diagrams were created using 50 different risk aversion for the Whalley&Wilmot model and 25 time intervalls for the fixed intervals, so the graphs look a bit smoother) 


## Live Hedging with Interactive Brokers
'ib_client' establishes a connection to Trader Workstation (TWS) through the official IBKR TWS API. The option itself is bought/sold manually in TWS. The programm detects it and automatically adjust its stock positons to be delta neutral

### Workflow
1. Connects to TWS on port 7497 (paper trading)
2. Read positons with 'reqPostion()'
3. Check the option. If there is no option, the programm ends. the hedger supports exactly one option contract:
(same underlying, strike, expiry and type('Call'/'Put'), the position size can be any number of contracts)
4. Create the hedger with the number of contracts and the multiplier recieved from TWS.
5. Subscribe to market data for the option
6. On every tick the time to maturity is calculated from the expiry date, Delta and Gamma are passed to the hedger. If the stock position is outside the band, the hedger returns the number of shares needet to move the positon back to the centre of the band (to the delta neutral target, so after the trade the position is fully delta neutral again.)
7. Send a market order for the underlying stock (while an order is open, all further ticks are ignored)
8. New ticks get accepetd once the order is filled, cancelld or rejected

### Safety Features
- Dry run mode ('dry_run=True'): orders are only printed
- One order at a time
- Paper trading port: (7497 by default)
- If the stock holdings reported by IB differ from the hedgers holdings (for example a forced liquidation), a warning is printed
- If the number of option contracts changes, the hedger adapts its target automatically
- If the options position is closed, hedgign stops and the remaining stock position is reported


## Code Structure
The hedging strategies are separated from the data source. The abstract class
('base_hedger.py') contains:

- attributes: 'contracts', 'multiplier', 'b', 'r', 'current_stock_holdings', 'n_trades', 'total_costs'
- 'rehedge()': moves the holdings to the delta-neutral target and counts trades and costs
- abstract method 'process_ticks()': decides whether to rehedge

Each strategy inherits from 'Hedger' and only adds what it needs:
- 'whalley_wilmott_hedging.py' adds 'risk_aversion' and
  'calculating_bandwidth()'; 'process_ticks()' rehedges when the holdings leave the band.
- 'fixed_interval_hedging.py' adds the interval 'k' and a step
  counter; 'process_ticks()' rehedges every k-th step.


## Results
Evaluated on 10_000 paths, for the same level of risk, Whalley-Wilmott achieves a higher mean of replication errors (which means lower cost) with less risk.
As long as the volatility used for pricing the option(and to compute Delta and Gamma) equals the volatility of the simulated paths (and volatility stays consistent) and there is no option fee, the mean hedging error (or replication error) is approximately -(average number of trades * transaction cost b). With b=1 the mean and the average number of trades are almost euqal.

The strategy can also make a profit when implied and realized volatility differ:
For Example you have a Call Option with an implied volatility of sigma_implied=0.25, but the realized Volatility turns out to be sigma_realized=0.5 ('create_gbm_paths' uses the realized volatility). As a result of you get a mean of 945.6 but the average number of trades is 42. Delta hedging a long option means selling after the stock has risen and buying after it has fallen. Because the stock moves much more than priced in, these gains are larger than the option premium paid upfront (its time value decays until expiry). A short Call would lose the same amount in this scenario.

## References
- Appendix 1 ('The best hedging strategy' by Elizabeth Whalley and Paul Wilmott: https://users.ox.ac.uk/~ofrcinfo/file_links/mf_papers/1999mf17.pdf
- Appendix 2 ('Efficient Analytic Approximation of the Optimal Hedging Strategy for a European Call Option with Transaction Costs' by Valeri. I. Zakamouline:
- Appendix 3 


