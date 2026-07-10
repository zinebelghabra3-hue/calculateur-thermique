"""thermibat — bibliothèque de calcul thermique pour parois de construction.

Modules :
    materials  — bibliothèque de matériaux (λ, ρ, Cp)
    walls      — parois multicouches (murs, toitures, planchers)
    thermal    — R, U, ponts thermiques, inertie, déphasage, seuils réglementaires
    reporting  — tableaux, graphiques, exports (CSV/Excel)
"""

from .materials import Material, MaterialLibrary
from .walls import Layer, Wall, SURFACE_RESISTANCE_PRESETS
from .thermal import (
    ThermalBridge,
    Thresholds,
    WallResult,
    RE2020_THRESHOLDS,
    RT2012_THRESHOLDS,
    resistance_totale,
    transmittance,
    hp_total,
    deperdition_totale,
    puissance_dissipee,
    inertie,
    dephasage_attenuation,
    evaluer_paroi,
)
from .reporting import (
    tableau_recapitulatif,
    graphique_barres,
    graphique_composition,
    exporter_csv,
    exporter_excel,
)

__all__ = [
    "Material",
    "MaterialLibrary",
    "Layer",
    "Wall",
    "SURFACE_RESISTANCE_PRESETS",
    "ThermalBridge",
    "Thresholds",
    "WallResult",
    "RE2020_THRESHOLDS",
    "RT2012_THRESHOLDS",
    "resistance_totale",
    "transmittance",
    "hp_total",
    "deperdition_totale",
    "puissance_dissipee",
    "inertie",
    "dephasage_attenuation",
    "evaluer_paroi",
    "tableau_recapitulatif",
    "graphique_barres",
    "graphique_composition",
    "exporter_csv",
    "exporter_excel",
]

__version__ = "0.1.0"
