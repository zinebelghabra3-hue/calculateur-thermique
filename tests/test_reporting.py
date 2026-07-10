import pandas as pd

from thermibat.reporting import (
    exporter_csv,
    exporter_excel,
    graphique_barres,
    graphique_composition,
    tableau_recapitulatif,
)
from thermibat.thermal import RE2020_THRESHOLDS, evaluer_paroi


def test_tableau_recapitulatif_columns(example_walls):
    resultats = [evaluer_paroi(w) for w in example_walls.values()]
    df = tableau_recapitulatif(resultats)
    assert len(df) == 5
    for col in ["Paroi", "R (m²·K/W)", "U (W/m²·K)", "Déphasage (h)"]:
        assert col in df.columns


def test_tableau_recapitulatif_avec_seuils_ajoute_colonne_conformite(example_walls):
    wall = example_walls["mur_beton_iti"]
    resultat = evaluer_paroi(wall)
    seuils = {resultat.nom: RE2020_THRESHOLDS["mur"]}
    df = tableau_recapitulatif([resultat], seuils=seuils)
    assert "Conforme U" in df.columns
    assert df.loc[0, "Conforme U"] in {"Oui", "Non"}


def test_graphique_barres_retourne_axes(example_walls):
    resultats = [evaluer_paroi(w) for w in example_walls.values()]
    df = tableau_recapitulatif(resultats)
    ax = graphique_barres(df, "U (W/m²·K)", titre="Transmittance U")
    assert ax is not None
    assert len(ax.patches) == len(df)


def test_graphique_composition_retourne_axes(example_walls):
    wall = example_walls["toiture_isolee"]
    ax = graphique_composition(wall)
    assert ax is not None
    assert len(ax.patches) == len(wall.layers)


def test_exporter_csv_cree_fichier(tmp_path, example_walls):
    resultats = [evaluer_paroi(w) for w in example_walls.values()]
    df = tableau_recapitulatif(resultats)
    chemin = tmp_path / "resume.csv"
    exporter_csv(df, chemin)
    assert chemin.exists()
    relu = pd.read_csv(chemin)
    assert len(relu) == len(df)


def test_exporter_excel_cree_fichier_multi_feuilles(tmp_path, example_walls):
    resultats = [evaluer_paroi(w) for w in example_walls.values()]
    df = tableau_recapitulatif(resultats)
    chemin = tmp_path / "resultats.xlsx"
    exporter_excel({"Résumé": df, "Détail": df}, chemin)
    assert chemin.exists()
    feuilles = pd.read_excel(chemin, sheet_name=None)
    assert set(feuilles) == {"Résumé", "Détail"}
