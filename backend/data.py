"""Étape 1 : récupération des données de marché."""
import pandas as pd
import yfinance as yf

ACTION = "ENR.DE"      # Siemens Energy, cotée à Francfort (Xetra)
INDICE = "^GDAXI"      # DAX, l'indice des 40 grandes entreprises allemandes
DEBUT = "2020-09-28"   # introduction en bourse de Siemens Energy


def charger_prix(action: str = ACTION, indice: str = INDICE, debut: str = DEBUT) -> pd.DataFrame:
    """Prix de clôture quotidiens de l'action et de l'indice."""
    # auto_adjust=True : prix corrigés des dividendes et des divisions d'actions
    prix = yf.download([action, indice], start=debut, auto_adjust=True, progress=False)["Close"]
    prix = prix.rename(columns={action: "action", indice: "indice"})

    # On garde seulement les jours où les deux ont un prix
    # (ex. 28/09/2020 : le DAX cote, mais l'action pas encore)
    return prix.dropna()
