"""Calculs thermiques : résistance, transmittance, ponts thermiques linéiques,
inertie, déphasage/atténuation et seuils réglementaires paramétrables.

Unités attendues :
    R (résistance)      — m²·K/W
    U (transmittance)   — W/(m²·K)
    ψ (psi)             — W/(m·K)
    L (longueur)        — m
    S (surface)         — m²
    ΔT (écart de temp.) — K
    H (déperdition)     — W/K
    Φ (puissance)       — W
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .walls import Wall

# Période de l'onde thermique journalière utilisée pour le déphasage/atténuation, en secondes.
PERIODE_DIURNE_S = 86400


def resistance_totale(wall: Wall) -> float:
    """Résistance thermique totale R = Σ(e_i/λ_i) + Rsi + Rse, en m²·K/W."""
    return sum(layer.resistance for layer in wall.layers) + wall.Rsi + wall.Rse


def transmittance(wall: Wall) -> float:
    """Transmittance thermique U = 1/R, en W/(m²·K)."""
    R = resistance_totale(wall)
    if R <= 0:
        raise ValueError(f"{wall.nom!r} : résistance totale nulle ou négative — U indéfini")
    return 1 / R


@dataclass(frozen=True)
class ThermalBridge:
    """Pont thermique linéique.

    Attributes:
        nom: désignation du pont thermique.
        psi: coefficient linéique ψ, en W/(m·K).
        length_m: longueur L, en m.
    """

    nom: str
    psi: float
    length_m: float

    def __post_init__(self) -> None:
        if self.psi < 0:
            raise ValueError(f"{self.nom!r} : ψ doit être ≥ 0 W/(m·K)")
        if self.length_m < 0:
            raise ValueError(f"{self.nom!r} : L doit être ≥ 0 m")

    @property
    def hp(self) -> float:
        """Contribution du pont thermique ψ×L, en W/K."""
        return self.psi * self.length_m


def hp_total(bridges: list[ThermalBridge]) -> float:
    """Somme des ponts thermiques linéiques HP_T = Σ ψ_j × L_j, en W/K."""
    return sum(b.hp for b in bridges)


def deperdition_totale(
    wall: Wall, surface_m2: float, bridges: list[ThermalBridge] | None = None
) -> float:
    """Coefficient de déperdition total H_total = U×S + HP_T, en W/K."""
    if surface_m2 <= 0:
        raise ValueError("La surface doit être > 0 m²")
    H_paroi = transmittance(wall) * surface_m2
    return H_paroi + hp_total(bridges or [])


def puissance_dissipee(H_total: float, delta_T: float) -> float:
    """Puissance thermique dissipée Φ = H_total × ΔT, en W."""
    return H_total * delta_T


def inertie(wall: Wall) -> float:
    """Inertie thermique I = Σ(ρ_i·Cp_i·e_i), en J/(m²·K)."""
    return sum(layer.heat_capacity_per_area for layer in wall.layers)


def dephasage_attenuation(
    wall: Wall, periode_s: float = PERIODE_DIURNE_S
) -> tuple[float, float]:
    """Déphasage φ (h) et facteur d'atténuation A (0–1) de l'onde thermique.

    Modèle semi-infini additif par couche :
        δ_i = √(2·α_i/ω), avec ω = 2π/T
        φ = Σ(e_i/δ_i) × T/(2π·3600)   [heures]
        A = exp(−Σ e_i/δ_i)

    Approximation valable pour une estimation de confort d'été ; ne remplace
    pas un calcul dynamique complet (méthode des différences finies, RT2020...).
    """
    omega = 2 * math.pi / periode_s
    xi = 0.0
    for layer in wall.layers:
        alpha = layer.material.diffusivite
        if alpha > 0:
            delta = math.sqrt(2 * alpha / omega)
            xi += layer.thickness_m / delta

    phase_h = xi * (periode_s / (2 * math.pi)) / 3600
    attenuation = math.exp(-xi) if xi < 700 else 0.0
    return round(phase_h, 1), round(attenuation, 4)


@dataclass
class Thresholds:
    """Seuils réglementaires paramétrables pour un type de paroi.

    Attributes:
        u_max: transmittance U maximale admissible, en W/(m²·K).
        dephasage_min: déphasage minimal visé, en h.
        inertie_forte: seuil d'inertie qualifiée de "forte", en kJ/(m²·K).
    """

    u_max: float
    dephasage_min: float = 8.0
    inertie_forte: float = 200.0


# Seuils par défaut (France) — paramétrables : construire ses propres Thresholds au besoin.
RE2020_THRESHOLDS: dict[str, Thresholds] = {
    "mur": Thresholds(u_max=0.18),
    "toiture": Thresholds(u_max=0.12),
    "plancher_bas": Thresholds(u_max=0.13),
}

RT2012_THRESHOLDS: dict[str, Thresholds] = {
    "mur": Thresholds(u_max=0.36),
    "toiture": Thresholds(u_max=0.20),
    "plancher_bas": Thresholds(u_max=0.27),
}


@dataclass
class WallResult:
    """Résultat complet du calcul thermique d'une paroi.

    Attributes:
        nom: désignation de la paroi.
        R: résistance thermique totale, m²·K/W.
        U: transmittance thermique, W/(m²·K).
        epaisseur_m: épaisseur totale, m.
        masse_kg_m2: masse surfacique, kg/m².
        inertie_j_m2k: inertie thermique, J/(m²·K).
        dephasage_h: déphasage de l'onde thermique, h.
        attenuation: facteur d'atténuation, 0–1.
    """

    nom: str
    R: float
    U: float
    epaisseur_m: float
    masse_kg_m2: float
    inertie_j_m2k: float
    dephasage_h: float
    attenuation: float

    def conforme_u(self, thresholds: Thresholds) -> bool:
        """True si U ≤ seuil.u_max."""
        return self.U <= thresholds.u_max

    def conforme_dephasage(self, thresholds: Thresholds) -> bool:
        """True si le déphasage atteint l'objectif de confort d'été."""
        return self.dephasage_h >= thresholds.dephasage_min


def evaluer_paroi(wall: Wall) -> WallResult:
    """Calcule l'ensemble des indicateurs thermiques d'une paroi."""
    R = round(resistance_totale(wall), 3)
    U = round(transmittance(wall), 4)
    dephasage_h, attenuation = dephasage_attenuation(wall)
    return WallResult(
        nom=wall.nom,
        R=R,
        U=U,
        epaisseur_m=round(wall.thickness_m, 3),
        masse_kg_m2=round(wall.mass_per_area, 1),
        inertie_j_m2k=round(inertie(wall), 0),
        dephasage_h=dephasage_h,
        attenuation=attenuation,
    )
