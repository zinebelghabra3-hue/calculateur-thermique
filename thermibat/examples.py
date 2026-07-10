"""5 parois d'exemple, utilisées par les tests et la documentation."""

from __future__ import annotations

from .materials import MaterialLibrary
from .walls import Layer, Wall


def build_example_walls(lib: MaterialLibrary) -> dict[str, Wall]:
    """Construit 5 parois représentatives à partir d'une bibliothèque de matériaux.

    Clés retournées : ``mur_beton_iti``, ``mur_bois_ossature``,
    ``toiture_isolee``, ``mur_brique_isolant``, ``plancher_bas``.
    """
    return {
        "mur_beton_iti": Wall.from_preset(
            "Mur béton + isolation intérieure",
            [
                Layer(lib.get("Enduit ciment"), 0.015),
                Layer(lib.get("Béton armé"), 0.20),
                Layer(lib.get("Laine de verre"), 0.12),
                Layer(lib.get("Plâtre"), 0.015),
            ],
            "mur",
        ),
        "mur_bois_ossature": Wall.from_preset(
            "Mur à ossature bois",
            [
                Layer(lib.get("Contreplaqué"), 0.012),
                Layer(lib.get("Fibre de bois"), 0.14),
                Layer(lib.get("Ouate de cellulose"), 0.045),
                Layer(lib.get("Contreplaqué"), 0.012),
            ],
            "mur",
        ),
        "toiture_isolee": Wall.from_preset(
            "Toiture terrasse isolée",
            [
                Layer(lib.get("Béton armé"), 0.15),
                Layer(lib.get("Polyuréthane (PIR)"), 0.16),
                Layer(lib.get("Plâtre"), 0.013),
            ],
            "toiture",
        ),
        "mur_brique_isolant": Wall.from_preset(
            "Mur brique creuse + isolant",
            [
                Layer(lib.get("Enduit ciment"), 0.015),
                Layer(lib.get("Brique creuse"), 0.20),
                Layer(lib.get("Laine de roche"), 0.14),
                Layer(lib.get("Plâtre"), 0.015),
            ],
            "mur",
        ),
        "plancher_bas": Wall.from_preset(
            "Plancher bas sur terre-plein",
            [
                Layer(lib.get("Béton armé"), 0.20),
                Layer(lib.get("Polystyrène extrudé (XPS)"), 0.12),
                Layer(lib.get("Carrelage"), 0.010),
            ],
            "plancher_bas",
        ),
    }
