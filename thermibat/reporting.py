"""Tableaux récapitulatifs, graphiques et exports (CSV/Excel) des résultats thermiques."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import pandas as pd

from .thermal import Thresholds, WallResult

if TYPE_CHECKING:
    from .walls import Wall


def tableau_recapitulatif(
    resultats: list[WallResult], seuils: dict[str, Thresholds] | None = None
) -> pd.DataFrame:
    """Construit un tableau récapitulatif à partir d'une liste de résultats.

    Args:
        resultats: résultats de ``evaluer_paroi`` pour une ou plusieurs parois.
        seuils: seuils optionnels {nom_paroi: Thresholds} pour ajouter une
            colonne de conformité U.
    """
    rows = []
    for r in resultats:
        row = {
            "Paroi": r.nom,
            "R (m²·K/W)": r.R,
            "U (W/m²·K)": r.U,
            "Épaisseur (cm)": round(r.epaisseur_m * 100, 1),
            "Masse (kg/m²)": r.masse_kg_m2,
            "Inertie (kJ/m²·K)": round(r.inertie_j_m2k / 1000, 1),
            "Déphasage (h)": r.dephasage_h,
            "Atténuation": r.attenuation,
        }
        if seuils and r.nom in seuils:
            row["Conforme U"] = "Oui" if r.conforme_u(seuils[r.nom]) else "Non"
        rows.append(row)
    return pd.DataFrame(rows)


def graphique_barres(df: pd.DataFrame, colonne: str, titre: str = "", ax=None):
    """Diagramme en barres d'une colonne numérique du tableau, une barre par paroi.

    Retourne l'objet ``matplotlib.axes.Axes`` utilisé.
    """
    import matplotlib.pyplot as plt

    if ax is None:
        _, ax = plt.subplots()
    ax.bar(df["Paroi"], df[colonne], color="#457B9D")
    ax.set_ylabel(colonne)
    ax.set_title(titre or colonne)
    ax.tick_params(axis="x", rotation=20)
    return ax


def graphique_composition(wall: "Wall", ax=None):
    """Diagramme en barres horizontales empilées de la composition d'une paroi.

    Retourne l'objet ``matplotlib.axes.Axes`` utilisé.
    """
    import matplotlib.pyplot as plt

    if ax is None:
        _, ax = plt.subplots()
    left = 0.0
    for layer in wall.layers:
        largeur_cm = layer.thickness_m * 100
        ax.barh(wall.nom, largeur_cm, left=left, label=layer.material.nom)
        left += largeur_cm
    ax.set_xlabel("Épaisseur cumulée (cm) — extérieur → intérieur")
    ax.legend(loc="upper right", fontsize=7)
    return ax


def exporter_csv(df: pd.DataFrame, chemin: str | Path) -> None:
    """Exporte un tableau au format CSV."""
    df.to_csv(chemin, index=False)


def exporter_excel(feuilles: dict[str, pd.DataFrame], chemin: str | Path) -> None:
    """Exporte plusieurs tableaux dans un classeur Excel multi-feuilles.

    Args:
        feuilles: {nom_feuille: DataFrame}. Les noms sont tronqués à 31
            caractères (limite Excel).
    """
    with pd.ExcelWriter(chemin, engine="openpyxl") as writer:
        for nom_feuille, df in feuilles.items():
            df.to_excel(writer, sheet_name=nom_feuille[:31], index=False)
