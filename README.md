This project is a simple approach to a delta hedging strategy published by Elizabeth Whalley & Paul Willomt. This project only deals with the case, when the transaction costs are fixed (Appendix 1 page 3).
File "monte_carlo_backtesting.py" is about a backtest. First of all, "simulate_gbm.py" creates different stock prices on the basis of the geometric brownian motion(Expected Return "mu" = 0.05). 
Afterwards the fixed cost model from Whalley & Wilmott traverses these paths and calculates mean, standard deviation, average number of trades, Var_95 and ES_95. The model gets compard with a simple fixe intervall hedge (for example rehedging every day, every week etc.).
At the end you get 3 Diagrams (Appendix 3) shwoing the two models in comparison. Take into account, that the option price, delta and gamma were calculated using the black and scholes assumptions. 
(The Diagrams were inspired by Appendix 2 from "Valeri. I. Zakamouline", Note: The Diagrams were created using 50values for the Whalley&Wilmot model and 25values for the fixed intervals, so the graphs would be smoother).

The centerpiece of this project however, is the api connection with the TWS API from IBKR. This allows the project to be used live in a paper trading account. The user can for example buy a AMD Call manually in the TWS and the programm will automatically adjust the stock position to be delta neutral.

