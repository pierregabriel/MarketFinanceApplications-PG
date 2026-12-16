"""Vérifications des règles de finance. Lancer depuis la racine : python -m pytest"""
import numpy as np
import pytest

from finance import black_scholes, fit_curve, fx_forward, payoff, strategy_stats


def test_parite_call_put():
    S, K, T, r, sigma, q = 100, 95, 0.5, 0.03, 0.25, 0.01
    call = black_scholes(S, K, T, r, sigma, "call", q)["price"]
    put = black_scholes(S, K, T, r, sigma, "put", q)["price"]
    assert call - put == pytest.approx(S * np.exp(-q * T) - K * np.exp(-r * T))


@pytest.mark.parametrize("kind", ["call", "put"])
def test_grecques_egales_aux_differences_finies(kind):
    args = dict(K=100, T=0.5, r=0.03, sigma=0.2, kind=kind, q=0.01)
    price = lambda **chg: float(black_scholes(**{"S": 105, **args, **chg})["price"])
    g = black_scholes(105, **args)
    h = 1e-4
    assert g["delta"] == pytest.approx((price(S=105 + h) - price(S=105 - h)) / (2 * h), rel=1e-4)
    assert g["gamma"] == pytest.approx((price(S=105 + h) - 2 * price() + price(S=105 - h)) / h**2, rel=1e-2)
    assert g["vega"] == pytest.approx((price(sigma=0.2 + h) - price(sigma=0.2 - h)) / (2 * h) / 100, rel=1e-4)
    assert g["rho"] == pytest.approx((price(r=0.03 + h) - price(r=0.03 - h)) / (2 * h) / 100, rel=1e-4)
    assert g["theta"] == pytest.approx(-(price(T=0.5 + h) - price(T=0.5 - h)) / (2 * h) / 365, rel=1e-4)


def test_covered_call_plafonne():
    legs = [("stock", 100, 1, 100), ("call", 105, -1, 3)]
    max_profit, max_loss, breakevens = strategy_stats(legs)
    assert max_profit == pytest.approx(8)          # 105 - 100 + 3
    assert max_loss == pytest.approx(-97)          # action à 0, prime gardée
    assert breakevens == pytest.approx([97])


def test_iron_condor_perte_max_egale_largeur_moins_credit():
    legs = [("put", 85, 1, 1), ("put", 90, -1, 2), ("call", 110, -1, 2), ("call", 115, 1, 1)]
    max_profit, max_loss, breakevens = strategy_stats(legs)
    assert max_profit == pytest.approx(2)
    assert max_loss == pytest.approx(-3)
    assert breakevens == pytest.approx([88, 112])


def test_gain_ou_perte_illimites():
    assert strategy_stats([("call", 100, 1, 5)])[0] is None
    assert strategy_stats([("call", 100, -1, 5)])[1] is None
    assert payoff([("put", 100, 1, 5)], [0])[0] == 95


@pytest.mark.parametrize("method", ["Linear", "Cubic spline", "Nelson-Siegel"])
def test_courbes_proches_des_piliers(method):
    t = [1 / 12, 0.25, 0.5, 1, 2, 5]
    rates = [4.35, 4.32, 4.24, 4.06, 3.71, 3.76]
    curve = fit_curve(t, rates, method)
    tolerance = 0.1 if method == "Nelson-Siegel" else 1e-9   # NS lisse : 10 bp max
    assert np.abs(curve(np.array(t)) - rates).max() < tolerance
    assert curve(0.01) == pytest.approx(curve(t[0]))           # plat avant le 1er pilier


def test_forward_fx():
    assert fx_forward(1.15, 0.04, 0.02, 0.25) > 1.15                # EUR en report si taux USD > EUR
    assert fx_forward(1.15, 0.03, 0.03, 5) == pytest.approx(1.15)
