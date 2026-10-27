import numpy as np 
from scipy.stats import norm

def black_scholes(
    S:float, 
    K:float, 
    T:float, 
    r:float, 
    sigma:float, 
    q:float, 
    option_type:str
):
    
    d1 = (np.log(S/K) + (r - q + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)

    if option_type == 'Call':
        price = S * np.exp(-q * T) * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
    elif option_type == 'Put':
        price = K * np.exp(-r * T) * norm.cdf(-d2) - S * np.exp(-q * T) * norm.cdf(-d1)
    else:
        raise ValueError(f"Invalid options type '{option_type}'.")

    return float(price)

def price_delta_gamma(
    S: float, 
    K: float, 
    T: float, 
    r: float, 
    sigma: float, 
    q: float, 
    option_type:str 
): 
    
    if option_type not in ['Call', 'Put']:
        raise ValueError(f"Invalid options type '{option_type}'.")

    d1 = (np.log(S / K) + (r - q + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)
   
    pdf_d1 = norm.pdf(d1)

    if option_type == 'Call':
        price = S * np.exp(-q * T) * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
        delta = np.exp(-q * T) * norm.cdf(d1)
        
    else:  # Put
        price = K * np.exp(-r * T) * norm.cdf(-d2) - S * np.exp(-q * T) * norm.cdf(-d1)
        delta = np.exp(-q * T) * (norm.cdf(d1) - 1.0)

    gamma = (np.exp(-q * T) * pdf_d1) / (S * sigma * np.sqrt(T))

    return price, delta, gamma



