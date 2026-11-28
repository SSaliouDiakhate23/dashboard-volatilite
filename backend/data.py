"""Récupération des données de marché, avec sauvegarde locale de secours."""
from pathlib import Path

import pandas as pd
import yfinance as yf

ACTION = "ENR.DE"      # Siemens Energy, cotée à Francfort (Xetra)
INDICE = "^GDAXI"      # DAX, l'indice des 40 grandes entreprises allemandes
DEBUT = "2020-09-28"   # introduction en bourse de Siemens Energy

SAUVEGARDE = Path(__file__).resolve().parent / "donnees" / "prix.csv"


class DonneesIndisponibles(Exception):
    """Ni Yahoo Finance ni la sauvegarde locale ne sont disponibles."""


def telecharger_prix(action: str = ACTION, indice: str = INDICE, debut: str = DEBUT) -> pd.DataFrame:
    """Prix de clôture quotidiens ajustés des dividendes, depuis Yahoo Finance."""
    prix = yf.download([action, indice], start=debut, auto_adjust=True, progress=False)["Close"]
    prix = prix.rename(columns={action: "action", indice: "indice"})
    # Seulement les jours où les deux ont un prix (le 28/09/2020, l'action ne cotait pas encore)
    return prix.dropna()


def charger_prix() -> pd.DataFrame:
    """Prix depuis Yahoo Finance ; en cas d'échec, depuis la dernière sauvegarde CSV."""
    try:
        prix = telecharger_prix()
        if prix.empty:
            raise ValueError("réponse vide de Yahoo Finance")
        SAUVEGARDE.parent.mkdir(exist_ok=True)
        prix.to_csv(SAUVEGARDE)
        prix.attrs["source"] = "Yahoo Finance"
        return prix
    except Exception as erreur:
        if not SAUVEGARDE.exists():
            raise DonneesIndisponibles(
                f"Yahoo Finance est indisponible ({erreur}) et aucune sauvegarde locale n'existe."
            ) from erreur
        prix = pd.read_csv(SAUVEGARDE, index_col="Date", parse_dates=True)
        prix.attrs["source"] = f"sauvegarde locale (données jusqu'au {prix.index[-1].date()})"
        return prix


def controle_qualite(prix: pd.DataFrame) -> dict:
    """Contrôles simples avant tout calcul."""
    rend = prix["action"].pct_change().dropna()
    return {
        "nb_seances": int(len(prix)),
        "valeurs_manquantes": int(prix.isna().sum().sum()),
        "dates_en_double": int(prix.index.duplicated().sum()),
        "derniere_date": prix.index[-1].date().isoformat(),
        "variations_extremes": [d.date().isoformat() for d in rend[rend.abs() > 0.30].index],
    }
