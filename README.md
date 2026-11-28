# Dashboard d'analyse de volatilité – Siemens Energy

Outil web permettant à un gérant de portefeuille d'analyser la volatilité d'une action cotée, ici **Siemens Energy** (`ENR.DE`, Xetra), comparée au **DAX**. Il répond à deux questions :

1. **Comment le niveau de volatilité a-t-il évolué ?**
2. **La situation actuelle paraît-elle particulière par rapport à l'historique ?**

![Dashboard](docs/captures/dashboard_clair.png)

## Résultats au 27/11/2026

| Indicateur | Valeur |
|---|---|
| Volatilité sur 20 séances (annualisée) | **77 %** |
| Position dans l'historique depuis 2020 | **94e percentile** : niveau *Élevé, proche d'Extrême* |
| Volatilité médiane depuis 2020 | 41 % |
| Volatilité du DAX | 23 % (médiane depuis 2020 : 14 %) |
| Bêta / DAX | 1,40 |
| Corrélation des rendements / DAX | 0,47 |

Le DAX est lui aussi plus agité que d'habitude (23 % contre 14 % en médiane), mais la volatilité de l'action est 3,3 fois la sienne : l'écart vient **surtout du titre**. Les pics historiques (140 à 160 %) correspondent aux crises de juin et octobre 2023, liées aux problèmes de qualité des éoliennes de Siemens Gamesa.

## Fonctionnalités

- Volatilité sur 20 séances de l'action et du DAX, avec les seuils P75 (*Élevé*) et P95 (*Extrême*) et les épisodes au-dessus du P95 surlignés.
- Indicateurs clés : volatilité actuelle, percentile historique, niveau, médiane, bêta et corrélation avec le DAX.
- Tableau des épisodes de volatilité extrême (début, fin, durée, pic).
- Contrôle qualité des données à chaque chargement : nombre de séances, valeurs manquantes, doublons, fraîcheur, variations de plus de 30 % en une séance.
- Choix de la période affichée (6 mois, 1 an, 3 ans, depuis l'introduction en bourse).
- Mode clair et mode sombre, affichage adapté aux petits écrans.

| Mode sombre | Mobile |
|---|---|
| ![Mode sombre](docs/captures/dashboard_sombre.png) | ![Mobile](docs/captures/dashboard_mobile.png) |

## Démarche

Le rapport complet est disponible dans [`docs/rapport.pdf`](docs/rapport.pdf). L'analyse est détaillée dans [`notebooks/01_analyse_volatilite.ipynb`](notebooks/01_analyse_volatilite.ipynb) :

1. **Analyse de fond** : définitions, présentation du titre, source et limites des données.
2. **Analyse de forme** : types, valeurs manquantes, doublons, continuité des dates.
3. **Analyse univariée** : prix, distribution des rendements journaliers, séances extrêmes.
4. **Analyse multivariée** : comparaison avec le DAX (base 100, écarts-types).
5. **Test d'hypothèse** : corrélation de Pearson entre les rendements de l'action et du DAX, puis calcul du bêta.
6. **Calcul de la volatilité** et vérification sur les événements de 2023.

**Méthode de calcul**

- Rendement journalier : `(prix du jour − prix de la veille) / prix de la veille`
- Volatilité : écart-type des 20 derniers rendements × √252 (252 séances par an)
- Percentile : part des séances passées où la volatilité était plus basse qu'aujourd'hui
- Niveaux : *Normal* sous le P75, *Élevé* du P75 au P89, *Élevé, proche d'Extrême* du P90 au P94, *Extrême* à partir du P95

## Architecture

```
Yahoo Finance ──► backend (Python)                       ──► frontend (React)
                  data.py        récupération + sauvegarde CSV de secours
                  indicators.py  calcul des indicateurs
                  main.py        API FastAPI : GET /api/volatilite
```

| Partie | Technologies |
|---|---|
| Données et calculs | Python, pandas, NumPy, yfinance |
| API | FastAPI, Uvicorn |
| Dashboard | React, Vite, Recharts |
| Analyse | Jupyter, Matplotlib, Seaborn, SciPy |
| Tests | pytest |

**Robustesse** : chaque téléchargement réussi est sauvegardé dans `backend/donnees/prix.csv`. Si Yahoo Finance ne répond pas, l'API utilise cette sauvegarde et l'indique dans le dashboard. Sans aucune donnée disponible, elle renvoie une erreur 503 avec un message explicite.

## Lancer le projet

**Prérequis** : Python 3.10 ou plus, Node.js 18 ou plus.

**1. API** (terminal 1)

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -r backend/requirements.txt
cd backend
uvicorn main:app --reload
```

L'API est disponible sur http://localhost:8000 et sa documentation interactive sur http://localhost:8000/docs.

**2. Dashboard** (terminal 2)

```bash
cd frontend
npm install
npm run dev
```

Ouvrir http://localhost:5173.

**3. Tests**

```bash
cd backend
pytest
```

## Structure

```
backend/
  data.py              récupération des prix, sauvegarde de secours, contrôle qualité
  indicators.py        rendements, volatilité, percentile, niveau, bêta
  main.py              API FastAPI
  test_*.py            tests
  donnees/prix.csv     dernière sauvegarde des prix
frontend/src/App.jsx   dashboard
notebooks/             analyse exploratoire
docs/                  figures, captures et rapport
```

## Limites

- **Fenêtre de 20 séances** : elle réagit vite aux chocs mais produit une courbe bruitée. Une fenêtre plus longue serait plus stable, mais plus lente à signaler un changement.
- **Seuils relatifs** : les percentiles dépendent de la période d'historique choisie (depuis 2020). Une autre période donnerait d'autres seuils.
- **Volatilité historique** : elle décrit le passé récent et ne constitue pas une prévision.
- **Source des données** : `yfinance` n'est pas une API officielle. En production, une source professionnelle (Bloomberg, Refinitiv) serait préférable.
- **Mise à jour** : les données sont chargées au premier appel de l'API, puis gardées en mémoire. Un redémarrage de l'API les actualise.
