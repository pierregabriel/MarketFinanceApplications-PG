"""Fonctions de finance pures (sans Streamlit), partagées par les pages et testées dans tests/."""
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import least_squares
from scipy.stats import norm


# --- Options -----------------------------------------------------------------

def black_scholes(S, K, T, r, sigma, kind="call", q=0.0):
    """Prix et grecques Black-Scholes (dividende continu q). S peut être un tableau ; T en années, > 0."""
    S = np.asarray(S, dtype=float)
    sign = 1 if kind == "call" else -1
    sqrt_t = np.sqrt(T)
    d1 = (np.log(S / K) + (r - q + sigma**2 / 2) * T) / (sigma * sqrt_t)
    d2 = d1 - sigma * sqrt_t
    disc_q, disc_r = np.exp(-q * T), np.exp(-r * T)
    theta = (-S * disc_q * norm.pdf(d1) * sigma / (2 * sqrt_t)
             - sign * r * K * disc_r * norm.cdf(sign * d2)
             + sign * q * S * disc_q * norm.cdf(sign * d1))
    return {
        "price": sign * (S * disc_q * norm.cdf(sign * d1) - K * disc_r * norm.cdf(sign * d2)),
        "delta": sign * disc_q * norm.cdf(sign * d1),
        "gamma": disc_q * norm.pdf(d1) / (S * sigma * sqrt_t),
        "theta": theta / 365,                                  # par jour calendaire
        "vega": S * disc_q * norm.pdf(d1) * sqrt_t / 100,      # pour +1 point de vol
        "rho": sign * K * T * disc_r * norm.cdf(sign * d2) / 100,  # pour +1 % de taux
    }


def payoff(legs, S):
    """P&L à l'échéance. legs = [(type, strike, quantité signée, prime payée)], type = call/put/stock."""
    S = np.asarray(S, dtype=float)
    total = np.zeros_like(S)
    for kind, K, qty, premium in legs:
        value = {"call": np.maximum(S - K, 0), "put": np.maximum(K - S, 0), "stock": S}[kind]
        total += qty * (value - premium)
    return total


def strategy_stats(legs):
    """Gain max, perte max (None = illimité) et points morts, lus directement sur la courbe de P&L."""
    S = np.linspace(0, 3 * max(K for _, K, _, _ in legs), 30_001)
    pl = payoff(legs, S)
    slope = pl[-1] - pl[-2]  # au-delà du dernier strike le P&L est une droite
    max_profit = None if slope > 1e-9 else pl.max()
    max_loss = None if slope < -1e-9 else pl.min()
    i = np.where(np.diff(np.sign(pl)) != 0)[0]
    breakevens = S[i] - pl[i] * (S[i + 1] - S[i]) / (pl[i + 1] - pl[i])
    return max_profit, max_loss, np.unique(np.round(breakevens, 2))


# --- Courbes de taux et FX ---------------------------------------------------

def nelson_siegel(t, b0, b1, b2, tau):
    x = np.asarray(t, dtype=float) / tau
    f = (1 - np.exp(-x)) / x
    return b0 + b1 * f + b2 * (f - np.exp(-x))


def fit_curve(t, rates, method):
    """Fonction taux(maturité) construite sur les piliers. Taux plat avant le 1er et après le dernier pilier."""
    t, rates = np.asarray(t, dtype=float), np.asarray(rates, dtype=float)
    if method == "Linear":
        curve = lambda x: np.interp(x, t, rates)
    elif method == "Cubic spline":
        curve = CubicSpline(t, rates, bc_type="natural")
    else:  # Nelson-Siegel calibré aux moindres carrés
        start = [rates[-1], rates[0] - rates[-1], 0.0, 1.0]
        fit = least_squares(lambda p: nelson_siegel(t, *p) - rates, start,
                            bounds=([-10, -10, -10, 0.05], [20, 20, 20, 10]))
        curve = lambda x: nelson_siegel(x, *fit.x)
    return lambda x: curve(np.clip(x, t[0], t[-1]))


def fx_forward(spot, r_quote, r_base, T):
    """Parité des taux. Jusqu'à 1 an : intérêts simples ACT/360 (marché monétaire) ; au-delà : composés annuels."""
    if T <= 1:
        accrual = T * 365 / 360
        return spot * (1 + r_quote * accrual) / (1 + r_base * accrual)
    return spot * ((1 + r_quote) / (1 + r_base)) ** T
