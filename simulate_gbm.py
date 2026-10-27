import numpy as np
import matplotlib.pyplot as plt

def create_gbm_paths(
    S0:float, 
    mu:float, 
    sigma:float, 
    T:float, 
    n_steps:int, 
    n_paths:int, 
    seed=None
):
    if seed is not None:
        np.random.seed(seed)

    dt = T / n_steps
   
    Z = np.random.standard_normal((n_paths, n_steps))
    
    S = np.zeros((n_paths, n_steps + 1))
    S[:, 0] = S0
    
    for t in range(1, n_steps + 1):
        S[:, t] = S[:, t - 1] * np.exp((mu - (sigma ** 2) / 2) * dt + sigma * np.sqrt(dt) * Z[:, t - 1])

    return S