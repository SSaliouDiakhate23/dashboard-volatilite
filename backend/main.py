"""API qui fournit les indicateurs de volatilité au dashboard.

Lancement : uvicorn main:app --reload  (depuis le dossier backend)
Documentation interactive : http://localhost:8000/docs
"""
from functools import lru_cache

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from data import ACTION, INDICE, charger_prix
from indicators import (FENETRE, SEUIL_ELEVE, SEUIL_EXTREME,
                        calculer_indicateurs, niveau, percentile_actuel)

app = FastAPI(title="API Volatilité", description="Indicateurs de volatilité de Siemens Energy")

# Autorise le dashboard React (port 5173) à appeler l'API
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_methods=["GET"])


@lru_cache(maxsize=1)
def indicateurs():
    # Données téléchargées une seule fois au premier appel, puis gardées en mémoire
    return calculer_indicateurs(charger_prix())


@app.get("/api/volatilite")
def volatilite():
    ind = indicateurs()
    p = percentile_actuel(ind["vol_action"])

    resume = {
        "action": ACTION,
        "indice": INDICE,
        "fenetre_jours": FENETRE,
        "date": ind.index[-1].date().isoformat(),
        "prix": round(float(ind["prix"].iloc[-1]), 2),
        "vol_action": round(float(ind["vol_action"].iloc[-1]), 4),
        "vol_dax": round(float(ind["vol_dax"].iloc[-1]), 4),
        "vol_mediane": round(float(ind["vol_action"].median()), 4),
        "percentile": round(p),
        "niveau": niveau(p),
        "seuil_eleve": round(float(ind["vol_action"].quantile(SEUIL_ELEVE / 100)), 4),
        "seuil_extreme": round(float(ind["vol_action"].quantile(SEUIL_EXTREME / 100)), 4),
    }

    serie = [
        {
            "date": date.date().isoformat(),
            "prix": round(float(ligne.prix), 2),
            "vol_action": round(float(ligne.vol_action), 4),
            "vol_dax": round(float(ligne.vol_dax), 4),
        }
        for date, ligne in ind.iterrows()
    ]

    return {"resume": resume, "serie": serie}
