from simulate_gbm import create_gbm_paths
from black_scholes_equation import price_delta_gamma
from whalley_wilmott_hedging import WhalleyWilmottHedging
from fixed_interval_hedging import FixedIntervalHedging
import numpy as np
import matplotlib.pyplot as plt
import pandas as pd

STEPS_PER_DAY = {'d':1, 'h':24, 'm':24*60, 's':24*60*60}

RISK_MEASURES = {
    'std': ('Std Deviation of Replication Error', 1), 
    'VaR_95': ('VaR of Replication Error', -1), 
    'ES_95' : ('ES of Replication Error', -1)

}

def payoff(S_T, K, option_type):
    if option_type == 'Call':
        return max(S_T - K, 0)
    if option_type == 'Put':
        return max(K - S_T, 0)
    raise ValueError(f"Unknown option_type '{option_type}'. Allowed: 'Call', 'Put'")

def run_single_path(path, deltas, gammas, ttm, option_price, K, r, option_fee, hedger, option_type):
    n_steps = len(path) - 1
    dt = ttm[0] - ttm[1]

    cash = -1 * (option_price * hedger.multiplier * hedger.contracts) - (abs(hedger.contracts) * option_fee)
 
    for i in range(0, n_steps):
        trade = hedger.process_ticks(deltas[i], gammas[i], ttm[i])
        cash -= trade * path[i]  
        cash *= np.exp(r * dt) # continuous interest payment (is equal to r)
        
    S_T = path[-1]

    cash += payoff(S_T, K, option_type) * hedger.multiplier * hedger.contracts 
    cash += S_T * hedger.current_stock_holdings 
    if hedger.current_stock_holdings != 0: # only if there are open postitions
        cash -= hedger.b
        hedger.n_trades += 1 
    cash -= hedger.total_costs

    return cash, hedger.n_trades 
    
def run_backtest(S0, K, T, r, mu, sigma, q, option_type, option_fee, unit, n_paths, seed, hedger_factory):
    n_steps = calculate_steps(unit, T)

    S = create_gbm_paths(S0, mu, sigma, T, n_steps, n_paths, seed)
    S_hedge = S[:, :-1]
    
    dt = T / n_steps
    ttm = T - np.arange(n_steps) *dt

    prices, deltas, gammas = price_delta_gamma(S_hedge, K, ttm, r, sigma, q, option_type)
    results_cash = []
    results_trades = []

    for i in range(n_paths):
        hedger = hedger_factory()
        cash, n_trades = run_single_path(S[i], deltas[i], gammas[i], ttm, prices[i, 0], K, r, option_fee, hedger, option_type)
        results_cash.append(cash)
        results_trades.append(n_trades)

    results_cash = np.array(results_cash)
    results_trades = np.array(results_trades)
    
    return results_cash, results_trades

def calculate_steps(unit:str, T:float) -> int:
    if unit not in STEPS_PER_DAY:
        raise ValueError(f'Unknown unit {unit}. Allowed: {list(STEPS_PER_DAY)} ')

    days = T * 365
    return int(round(days * STEPS_PER_DAY[unit]))

def summarize_results(results_cash, results_trades):
    VaR_95 = np.percentile(results_cash, 5)

    return {
        'mean': results_cash.mean(),
        'std': results_cash.std(),
        'VaR_95': VaR_95,
        'ES_95': results_cash[results_cash <= VaR_95].mean(),
        'mean_trades': results_trades.mean(),
        'std_trades': results_trades.std(),
    }
    
def compare_strategy_parameters(name, param_values, hedger_for_param, S0, K, T, r, mu, sigma, q, option_type, option_fee, unit, n_paths, seed):
    rows = []

    for value in param_values:
        results_cash, results_trades = run_backtest(S0, K, T, r, mu, sigma, q, option_type, option_fee, unit, n_paths, seed, hedger_factory=lambda:hedger_for_param(value))
        stats = summarize_results(results_cash, results_trades)
        stats['strategy'] = name
        stats['parameter'] = value
        rows.append(stats)
        
    return pd.DataFrame(rows)

def plot_frontier(table, risk_measure, ax):
    label, factor = RISK_MEASURES[risk_measure]
    for name, group in table.groupby('strategy'):
        ax.plot(factor * group[risk_measure], group['mean'], marker='o', label=name)
    ax.set_xlabel(label)
    ax.set_ylabel('Mean of Replication Error')
    ax.set_title(f'Mean-{label}')
    ax.grid(alpha=0.3)
    plt.legend()

def plot_all_frontiers(table):
    fig, axes = plt.subplots(1, 3, figsize=(18, 5), sharey=True)
    for ax, risk_measure in zip(axes, RISK_MEASURES):
        plot_frontier(table, risk_measure, ax)
    plt.tight_layout()
    plt.show()
    
def main():
    r = 0.05
    params = dict(S0=100, K=100, T=365/365, r=r, mu=0.05, sigma=0.25, q=0, option_type='Call', option_fee=0, unit='d', n_paths=10000, seed=41)

    results_cash, results_trades = run_backtest(
        **params,
        hedger_factory=lambda: WhalleyWilmottHedging(risk_aversion=0.01, contracts=-1, b=1, r=r, multiplier=100)
    )    
    
    stats = summarize_results(results_cash, results_trades)
    print(f"mean:{stats['mean']:}  std: {stats['std']:7.2f}  mean_trades:{stats['mean_trades']} VaR: {stats['VaR_95']}, ES_95: {stats['ES_95']}")

    ww_table = compare_strategy_parameters(
        name = 'Whalley-Wilmott',
        param_values = np.logspace(-4, 1, 20),
        hedger_for_param = lambda g: WhalleyWilmottHedging(risk_aversion=g, contracts=-1, b=1, r=r, multiplier=100),
        **params
    )

    
    results_cash, results_trades = run_backtest(
        **params,
        hedger_factory = lambda: FixedIntervalHedging(k=7, contracts=-1, multiplier=100, b=1, r=r)
    )

    stats = summarize_results(results_cash, results_trades)
    print(f"mean:{stats['mean']:}  std: {stats['std']:7.2f}  mean_trades:{stats['mean_trades']} VaR: {stats['VaR_95']}, ES_95: {stats['ES_95']}")
    
    bs_table = compare_strategy_parameters(
        name = 'Black-and-Scholes (fixed Intervals)',
        param_values = [1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20],
        hedger_for_param = lambda g: FixedIntervalHedging(k=g, contracts=-1, multiplier=100, b=1, r=r),
        **params
    )
    
    table = pd.concat([ww_table, bs_table], ignore_index=True)

    plot_all_frontiers(table)
   
if __name__ == '__main__':
    main()
        