"""Calcul des indicateurs de volatilité.

prix  ->  rendements journaliers  ->  volatilité sur 20 jours (annualisée)
      ->  percentile de la volatilité actuelle dans l'historique  ->  niveau
"""
import numpy as np
import pandas as pd

JOURS_BOURSE_PAR_AN = 252   # nombre moyen de séances de bourse dans une année
FENETRE = 20                # environ 1 mois de bourse

# Seuils de lecture de la volatilité actuelle (percentile de l'historique)
SEUIL_ELEVE = 75
SEUIL_EXTREME = 95


def rendements(prix: pd.DataFrame) -> pd.DataFrame:
    """Variation en % d'un jour à l'autre."""
    return prix.pct_change().dropna()


def volatilite(rend: pd.Series, fenetre: int = FENETRE) -> pd.Series:
    """Écart-type des rendements sur les `fenetre` derniers jours, ramené à l'année."""
    return rend.rolling(fenetre).std() * np.sqrt(JOURS_BOURSE_PAR_AN)


def percentile_actuel(serie: pd.Series) -> float:
    """Part (en %) des jours passés où la valeur était plus basse qu'aujourd'hui."""
    serie = serie.dropna()
    return float((serie < serie.iloc[-1]).mean() * 100)


def niveau(percentile: float) -> str:
    """Traduit un percentile en niveau lisible pour le gérant."""
    if percentile >= SEUIL_EXTREME:
        return "Extrême"
    if percentile >= SEUIL_EXTREME - 5:
        return "Élevé, proche d'Extrême"
    if percentile >= SEUIL_ELEVE:
        return "Élevé"
    return "Normal"


def beta(rend_action: pd.Series, rend_indice: pd.Series) -> float:
    """Variation moyenne de l'action (en %) quand l'indice varie de 1 %.

    Pente de la droite de régression : covariance / variance de l'indice.
    """
    return float(rend_action.cov(rend_indice) / rend_indice.var())


def calculer_indicateurs(prix: pd.DataFrame) -> pd.DataFrame:
    """Une ligne par jour : prix, rendement, volatilité de l'action et du DAX."""
    rend = rendements(prix)
    tableau = pd.DataFrame({
        "prix": prix["action"],
        "rendement": rend["action"],
        "vol_action": volatilite(rend["action"]),
        "vol_dax": volatilite(rend["indice"]),
    })
    return tableau.dropna()
