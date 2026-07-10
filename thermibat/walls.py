"""Modélisation de parois multicouches (murs, toitures, planchers bas).

Unités attendues :
    thickness_m — épaisseur de couche, en mètres (m)
    Rsi, Rse    — résistances superficielles, en m²·K/W
"""

from __future__ import annotations

from dataclasses import dataclass

from .materials import Material

# Épaisseur maximale plausible d'une couche de paroi, en m (garde-fou anti-erreur d'unité).
MAX_LAYER_THICKNESS_M = 2.0


@dataclass(frozen=True)
class Layer:
    """Couche d'une paroi : un matériau et son épaisseur.

    Attributes:
        material: matériau de la couche.
        thickness_m: épaisseur, en mètres (m).
    """

    material: Material
    thickness_m: float

    def __post_init__(self) -> None:
        if self.thickness_m <= 0:
            raise ValueError(f"Épaisseur de couche invalide : {self.thickness_m} m (doit être > 0)")
        if self.thickness_m > MAX_LAYER_THICKNESS_M:
            raise ValueError(
                f"Épaisseur de couche implausible : {self.thickness_m} m "
                f"(max {MAX_LAYER_THICKNESS_M} m). Vérifiez l'unité — attendu en mètres, pas en cm."
            )

    @property
    def resistance(self) -> float:
        """Résistance thermique de la couche R = e/λ, en m²·K/W."""
        return self.thickness_m / self.material.lambda_

    @property
    def mass_per_area(self) -> float:
        """Masse surfacique de la couche = ρ·e, en kg/m²."""
        return self.material.rho * self.thickness_m

    @property
    def heat_capacity_per_area(self) -> float:
        """Capacité thermique surfacique de la couche = ρ·Cp·e, en J/(m²·K)."""
        return self.material.rho * self.material.cp * self.thickness_m


# Résistances superficielles usuelles par type de paroi (RE2020/RT2012), en m²·K/W.
SURFACE_RESISTANCE_PRESETS: dict[str, dict[str, float]] = {
    "mur": {"Rsi": 0.13, "Rse": 0.04},
    "toiture": {"Rsi": 0.10, "Rse": 0.04},
    "plancher_bas": {"Rsi": 0.17, "Rse": 0.04},
}


@dataclass
class Wall:
    """Paroi multicouche (mur, toiture ou plancher).

    Attributes:
        nom: désignation de la paroi.
        layers: couches, listées de l'extérieur vers l'intérieur.
        Rsi: résistance superficielle intérieure, en m²·K/W.
        Rse: résistance superficielle extérieure, en m²·K/W.
    """

    nom: str
    layers: list[Layer]
    Rsi: float = 0.13
    Rse: float = 0.04

    def __post_init__(self) -> None:
        if not self.layers:
            raise ValueError(f"{self.nom!r} : une paroi doit comporter au moins une couche")
        if self.Rsi <= 0 or self.Rse <= 0:
            raise ValueError(f"{self.nom!r} : Rsi et Rse doivent être > 0 m²·K/W")

    @classmethod
    def from_preset(cls, nom: str, layers: list[Layer], type_paroi: str) -> "Wall":
        """Crée une paroi avec les résistances superficielles standard du type donné.

        Args:
            type_paroi: un des types définis dans ``SURFACE_RESISTANCE_PRESETS``
                (``"mur"``, ``"toiture"`` ou ``"plancher_bas"``).
        """
        if type_paroi not in SURFACE_RESISTANCE_PRESETS:
            raise ValueError(
                f"Type de paroi inconnu : {type_paroi!r}. "
                f"Attendu parmi {list(SURFACE_RESISTANCE_PRESETS)}"
            )
        preset = SURFACE_RESISTANCE_PRESETS[type_paroi]
        return cls(nom=nom, layers=layers, Rsi=preset["Rsi"], Rse=preset["Rse"])

    @property
    def thickness_m(self) -> float:
        """Épaisseur totale des couches, en m."""
        return sum(layer.thickness_m for layer in self.layers)

    @property
    def mass_per_area(self) -> float:
        """Masse surfacique totale, en kg/m²."""
        return sum(layer.mass_per_area for layer in self.layers)
