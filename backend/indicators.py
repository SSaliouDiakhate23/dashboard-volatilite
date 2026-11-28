"""Étape 2 : calcul des indicateurs de volatilité.

Chaîne de calcul :
    prix  ->  rendements journaliers  ->  volatilité glissante (annualisée)
          ->  position de la volatilité actuelle dans son historique (percentile)
"""
import numpy as np
import pandas as pd

JOURS_BOURSE_PAR_AN = 252   # nombre moyen de séances de bourse dans une année
FENETRE_COURTE = 20         # environ 1 mois de bourse
FENETRE_LONGUE = 60         # environ 3 mois de bourse

# Seuils de lecture de la volatilité actuelle (en percentile de l'historique)
SEUIL_ELEVE = 75            # plus haute que 75 % des jours passés
SEUIL_EXTREME = 95          # plus haute que 95 % des jours passés


def rendements(prix: pd.DataFrame) -> pd.DataFrame:
    """Variation en % d'un jour à l'autre : (prix du jour - prix de la veille) / prix de la veille."""
    return prix.pct_change().dropna()


def volatilite_glissante(rend: pd.Series, fenetre: int) -> pd.Series:
    """Écart-type des rendements sur les `fenetre` derniers jours, exprimé par an.

    On multiplie par racine(252) pour passer d'une volatilité journalière
    à une volatilité annuelle, l'unité utilisée par les gérants.
    """
    return rend.rolling(fenetre).std() * np.sqrt(JOURS_BOURSE_PAR_AN)


def percentile_actuel(serie: pd.Series) -> float:
    """Part (en %) des jours de l'historique où la valeur était plus basse qu'aujourd'hui."""
    serie = serie.dropna()
    return float((serie < serie.iloc[-1]).mean() * 100)


def niveau(percentile: float) -> str:
    """Traduit un percentile en message simple pour le gérant."""
    if percentile >= SEUIL_EXTREME:
        return "Extrême"
    if percentile >= SEUIL_ELEVE:
        return "Élevé"
    return "Normal"


def calculer_indicateurs(prix: pd.DataFrame) -> pd.DataFrame:
    """Tableau jour par jour avec toutes les séries utiles au dashboard."""
    rend = rendements(prix)
    tableau = pd.DataFrame({
        "prix": prix["action"],
        "rendement": rend["action"],
        "vol_20j": volatilite_glissante(rend["action"], FENETRE_COURTE),
        "vol_60j": volatilite_glissante(rend["action"], FENETRE_LONGUE),
        "vol_indice_20j": volatilite_glissante(rend["indice"], FENETRE_COURTE),
    })
    # Volatilité relative : combien de fois l'action est plus agitée que le marché
    tableau["vol_relative"] = tableau["vol_20j"] / tableau["vol_indice_20j"]
    return tableau.dropna()
