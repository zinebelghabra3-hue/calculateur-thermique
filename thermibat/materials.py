"""Bibliothèque de matériaux de construction et leurs propriétés thermophysiques.

Unités attendues :
    λ (lambda) — conductivité thermique, en W/(m·K)
    ρ (rho)    — masse volumique, en kg/m³
    Cp         — capacité thermique massique, en J/(kg·K)
"""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from pathlib import Path

DEFAULT_MATERIALS_CSV = Path(__file__).parent / "data" / "materials.csv"


@dataclass(frozen=True)
class Material:
    """Matériau de construction avec ses propriétés thermophysiques.

    Attributes:
        nom: désignation du matériau.
        lambda_: conductivité thermique λ, en W/(m·K).
        rho: masse volumique ρ, en kg/m³.
        cp: capacité thermique massique Cp, en J/(kg·K).
    """

    nom: str
    lambda_: float
    rho: float
    cp: float

    def __post_init__(self) -> None:
        if self.lambda_ <= 0:
            raise ValueError(f"{self.nom!r} : λ doit être > 0 W/(m·K), reçu {self.lambda_}")
        if self.rho <= 0:
            raise ValueError(f"{self.nom!r} : ρ doit être > 0 kg/m³, reçu {self.rho}")
        if self.cp <= 0:
            raise ValueError(f"{self.nom!r} : Cp doit être > 0 J/(kg·K), reçu {self.cp}")

    @property
    def diffusivite(self) -> float:
        """Diffusivité thermique α = λ / (ρ·Cp), en m²/s."""
        return self.lambda_ / (self.rho * self.cp)

    @property
    def effusivite(self) -> float:
        """Effusivité thermique b = √(λ·ρ·Cp), en J/(m²·K·√s)."""
        return math.sqrt(self.lambda_ * self.rho * self.cp)

    @property
    def capacite_volumique(self) -> float:
        """Capacité thermique volumique Cvol = ρ·Cp, en J/(m³·K)."""
        return self.rho * self.cp


class MaterialLibrary:
    """Bibliothèque de matériaux indexée par nom."""

    def __init__(self, materials: dict[str, Material] | None = None) -> None:
        self._materials: dict[str, Material] = dict(materials or {})

    @classmethod
    def from_csv(cls, path: str | Path = DEFAULT_MATERIALS_CSV) -> "MaterialLibrary":
        """Charge la bibliothèque depuis un CSV à colonnes ``nom,λ,ρ,Cp``."""
        path = Path(path)
        materials: dict[str, Material] = {}
        with path.open("r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                mat = Material(
                    nom=row["nom"],
                    lambda_=float(row["λ"]),
                    rho=float(row["ρ"]),
                    cp=float(row["Cp"]),
                )
                materials[mat.nom] = mat
        return cls(materials)

    def get(self, nom: str) -> Material:
        """Retourne le matériau `nom`, lève KeyError s'il est absent."""
        try:
            return self._materials[nom]
        except KeyError:
            raise KeyError(f"Matériau inconnu : {nom!r}. Disponibles : {self.names()}") from None

    def add(self, material: Material) -> None:
        """Ajoute ou remplace un matériau dans la bibliothèque."""
        self._materials[material.nom] = material

    def names(self) -> list[str]:
        """Liste triée des noms de matériaux disponibles."""
        return sorted(self._materials)

    def __contains__(self, nom: object) -> bool:
        return nom in self._materials

    def __iter__(self):
        return iter(self._materials.values())

    def __len__(self) -> int:
        return len(self._materials)
