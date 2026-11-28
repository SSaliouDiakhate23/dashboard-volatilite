"""API qui fournit les indicateurs de volatilité au dashboard.

Lancement : uvicorn main:app --reload  (depuis le dossier backend)
Documentation interactive : http://localhost:8000/docs
"""
from functools import lru_cache

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from data import ACTION, INDICE, DonneesIndisponibles, charger_prix, controle_qualite
from indicators import (FENETRE, SEUIL_ELEVE, SEUIL_EXTREME, beta,
                        calculer_indicateurs, niveau, percentile_actuel, rendements)

app = FastAPI(title="API Volatilité", description="Indicateurs de volatilité de Siemens Energy")

# Autorise le dashboard React (port 5173) à appeler l'API
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_methods=["GET"])


@lru_cache(maxsize=1)
def donnees():
    # Données chargées une seule fois au premier appel, puis gardées en mémoire
    prix = charger_prix()
    return prix, calculer_indicateurs(prix)


@app.get("/api/volatilite")
def volatilite():
    try:
        prix, ind = donnees()
    except DonneesIndisponibles as erreur:
        raise HTTPException(status_code=503, detail=str(erreur))

    rend = rendements(prix)
    p = percentile_actuel(ind["vol_action"])
    seuil_extreme = float(ind["vol_action"].quantile(SEUIL_EXTREME / 100))

    resume = {
        "action": ACTION,
        "indice": INDICE,
        "source": prix.attrs.get("source", "Yahoo Finance"),
        "fenetre_jours": FENETRE,
        "date": ind.index[-1].date().isoformat(),
        "prix": round(float(ind["prix"].iloc[-1]), 2),
        "vol_action": round(float(ind["vol_action"].iloc[-1]), 4),
        "vol_dax": round(float(ind["vol_dax"].iloc[-1]), 4),
        "vol_mediane": round(float(ind["vol_action"].median()), 4),
        "percentile": round(p),
        "niveau": niveau(p),
        "seuil_eleve": round(float(ind["vol_action"].quantile(SEUIL_ELEVE / 100)), 4),
        "seuil_extreme": round(seuil_extreme, 4),
        "beta": round(beta(rend["action"], rend["indice"]), 2),
        "correlation": round(float(rend["action"].corr(rend["indice"])), 2),
    }

    serie = [
        {
            "date": date.date().isoformat(),
            "prix": round(float(ligne.prix), 2),
            "vol_action": round(float(ligne.vol_action), 4),
            "vol_dax": round(float(ligne.vol_dax), 4),
            "anomalie": bool(ligne.vol_action >= seuil_extreme),
        }
        for date, ligne in ind.iterrows()
    ]

    return {"resume": resume, "qualite": controle_qualite(prix), "serie": serie}
