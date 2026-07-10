# Glossaire — symboles et unités

## Matériaux (`thermibat.materials`)

| Symbole | Nom | Unité | Description |
|---|---|---|---|
| λ (lambda) | Conductivité thermique | W/(m·K) | Capacité d'un matériau à conduire la chaleur. Plus λ est bas, meilleur isolant. |
| ρ (rho) | Masse volumique | kg/m³ | Masse par unité de volume. |
| Cp | Capacité thermique massique | J/(kg·K) | Énergie nécessaire pour élever 1 kg du matériau de 1 K. |
| α (alpha) | Diffusivité thermique | m²/s | α = λ/(ρ·Cp). Vitesse de propagation d'une variation de température. |
| b | Effusivité thermique | J/(m²·K·√s) | b = √(λ·ρ·Cp). Capacité à absorber/restituer un choc thermique en surface. |
| Cvol | Capacité thermique volumique | J/(m³·K) | Cvol = ρ·Cp. Énergie stockée par unité de volume et de degré. |

## Parois (`thermibat.walls`)

| Symbole | Nom | Unité | Description |
|---|---|---|---|
| e | Épaisseur de couche | m | Épaisseur d'une couche de matériau (`Layer.thickness_m`). **Toujours en mètres**, pas en cm. |
| Rsi | Résistance superficielle intérieure | m²·K/W | Résistance à l'échange thermique côté intérieur (convection + rayonnement). |
| Rse | Résistance superficielle extérieure | m²·K/W | Idem côté extérieur. |

Valeurs par défaut (`SURFACE_RESISTANCE_PRESETS`) :

| Type de paroi | Rsi | Rse |
|---|---|---|
| Mur | 0.13 | 0.04 |
| Toiture | 0.10 | 0.04 |
| Plancher bas | 0.17 | 0.04 |

## Calculs thermiques (`thermibat.thermal`)

| Symbole | Nom | Unité | Relation |
|---|---|---|---|
| R | Résistance thermique totale | m²·K/W | R = Σ(e_i/λ_i) + Rsi + Rse |
| U | Transmittance thermique | W/(m²·K) | U = 1/R. Mesure les déperditions par m² et par degré d'écart. |
| ψ (psi) | Coefficient linéique d'un pont thermique | W/(m·K) | Déperdition supplémentaire par mètre de linéaire de pont thermique. |
| L | Longueur d'un pont thermique | m | |
| HP_T | Déperditions par ponts thermiques | W/K | HP_T = Σ ψ_j × L_j |
| S | Surface de la paroi | m² | |
| H (paroi) | Coefficient de déperdition surfacique | W/K | H = U × S |
| H_total | Coefficient de déperdition total | W/K | H_total = H + HP_T |
| ΔT | Écart de température intérieur/extérieur | K | ΔT = Ti − Te |
| Φ (phi) | Puissance thermique dissipée | W | Φ = H_total × ΔT |
| ms (masse) | Masse surfacique | kg/m² | ms = Σ(ρ_i × e_i) |
| I (inertie) | Inertie thermique | J/(m²·K) | I = Σ(ρ_i × Cp_i × e_i) |
| φ (phase) | Déphasage thermique | h | Décalage temporel entre l'onde de chaleur extérieure et son effet côté intérieur. |
| A | Facteur d'atténuation | 0–1 | Réduction de l'amplitude de l'onde thermique (0 = atténuation totale, 1 = aucune). |
| U_max | Seuil de transmittance admissible | W/(m²·K) | Paramètre de `Thresholds`, comparé à U. |

## Reporting (`thermibat.reporting`)

Les tableaux (`tableau_recapitulatif`) et exports (`exporter_csv`,
`exporter_excel`) reprennent les unités ci-dessus, avec les conversions
d'affichage suivantes :

- Épaisseur affichée en **cm** (× 100 par rapport à `epaisseur_m`).
- Inertie affichée en **kJ/(m²·K)** (÷ 1000 par rapport à `inertie_j_m2k`).

## Note sur les symboles Unicode

Certaines API internes conservent les symboles Unicode (`λ`, `ρ`) dans les
en-têtes du CSV `thermibat/data/materials.csv`, pour rester lisibles par un
non-développeur qui l'ouvrirait dans un tableur. En Python, les mêmes
grandeurs sont exposées avec des noms ASCII (`lambda_`, `rho`, `cp`) pour
éviter les problèmes d'encodage/autocomplétion selon les éditeurs.
