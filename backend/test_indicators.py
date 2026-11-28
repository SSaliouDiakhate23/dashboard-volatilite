"""Tests des calculs de volatilité.  Lancement : pytest (depuis le dossier backend)"""
import numpy as np
import pandas as pd

from indicators import beta, niveau, percentile_actuel, rendements, volatilite


def test_rendement_simple():
    # 100 € puis 103 € : +3 %
    prix = pd.DataFrame({"action": [100.0, 103.0]})
    assert abs(rendements(prix)["action"].iloc[0] - 0.03) < 1e-12


def test_volatilite_nulle_si_prix_constant():
    # Un prix qui ne bouge pas a une volatilité nulle
    rend = pd.Series([0.0] * 30)
    assert volatilite(rend).dropna().eq(0).all()


def test_volatilite_annualisee():
    # Rendements de +1 % / -1 % en alternance : écart-type journalier connu, multiplié par racine(252)
    rend = pd.Series([0.01, -0.01] * 15)
    attendu = rend.tail(20).std() * np.sqrt(252)
    assert abs(volatilite(rend).iloc[-1] - attendu) < 1e-12


def test_percentile_et_niveau():
    serie = pd.Series(range(1, 101))   # aujourd'hui = 100, la valeur la plus haute
    assert percentile_actuel(serie) == 99
    assert niveau(99) == "Extrême"
    assert niveau(92) == "Élevé, proche d'Extrême"
    assert niveau(80) == "Élevé"
    assert niveau(50) == "Normal"


def test_beta():
    # Une action qui bouge toujours 2 fois plus que l'indice a un bêta de 2
    indice = pd.Series([0.01, -0.02, 0.015, -0.005])
    assert abs(beta(2 * indice, indice) - 2) < 1e-12
