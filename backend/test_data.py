"""Tests du chargement des données.  Lancement : pytest (depuis le dossier backend)"""
import data


def test_secours_si_yahoo_indisponible(monkeypatch):
    # Si Yahoo Finance ne répond pas, on doit lire la sauvegarde locale
    def panne(*args, **kwargs):
        raise ConnectionError("Yahoo Finance ne répond pas")

    monkeypatch.setattr(data, "telecharger_prix", panne)
    prix = data.charger_prix()
    assert not prix.empty
    assert prix.attrs["source"].startswith("sauvegarde locale")


def test_controle_qualite():
    qualite = data.controle_qualite(data.charger_prix())
    assert qualite["valeurs_manquantes"] == 0
    assert qualite["dates_en_double"] == 0
