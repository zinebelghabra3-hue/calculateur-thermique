import math


class Material:
    def __init__(self, nom, λ, ρ, Cp):
        self.nom = nom
        self.λ = λ
        self.ρ = ρ
        self.Cp = Cp

    @property
    def diffusivité(self):
        return self.λ / (self.ρ * self.Cp)

    @property
    def effusivité(self):
        return math.sqrt(self.λ * self.ρ * self.Cp)

    @property
    def capacité_volumique(self):
        return self.ρ * self.Cp


def calculate_wall(couches, Rsi=0.13, Rse=0.04):
    """
    couches = [(Material, épaisseur_m), ...]
    Rsi, Rse = résistances superficielles (m²·K/W)
    """
    if not couches:
        return None

    R_total = sum(e / m.λ for m, e in couches) + Rsi + Rse
    U = 1 / R_total if R_total > 0 else 0
    épaisseur = sum(e for _, e in couches)
    masse = sum(m.ρ * e for m, e in couches)
    inertie = sum(m.ρ * m.Cp * e for m, e in couches)  # J/m²·K

    déphasage, atténuation = _déphasage_atténuation(couches)

    return {
        "R_total": round(R_total, 2),
        "U": round(U, 3),
        "épaisseur": round(épaisseur, 3),
        "masse": round(masse, 1),
        "inertie": round(inertie, 0),
        "déphasage": round(déphasage, 1),
        "atténuation": round(atténuation, 4),
    }


def _déphasage_atténuation(couches):
    """
    Modèle semi-infini additif par couche.
    δ_i = sqrt(2·α_i/ω)  où ω = 2π/T, T = 86400 s
    φ (h) = Σ(e_i/δ_i) × T/(2π·3600)
    A     = exp(−Σ e_i/δ_i)
    """
    T = 86400
    omega = 2 * math.pi / T
    xi = 0.0
    for mat, e in couches:
        if mat.diffusivité > 0:
            delta = math.sqrt(2 * mat.diffusivité / omega)
            xi += e / delta

    phase_h = xi * (T / (2 * math.pi)) / 3600
    attenuation = math.exp(-xi) if xi < 700 else 0.0
    return min(round(phase_h, 1), 15.0), round(attenuation, 4)
