# thermibat

Bibliothèque Python de calcul thermique pour parois de construction
(murs, toitures, planchers bas) : résistance R, transmittance U, ponts
thermiques linéiques, inertie, déphasage/atténuation, et seuils
réglementaires paramétrables (RE2020, RT2012 ou seuils personnalisés).

Utilisée par l'application Streamlit du dépôt (`app.py`), mais indépendante
de tout framework — elle s'utilise aussi bien dans un script, un notebook,
ou une autre application.

## Installation

Le package fait partie du projet `energy-tool` géré avec `uv` :

```bash
uv sync
```

## Modules

| Module | Rôle |
|---|---|
| `thermibat.materials` | `Material`, `MaterialLibrary` — bibliothèque de matériaux (λ, ρ, Cp), chargée depuis un CSV |
| `thermibat.walls` | `Layer`, `Wall` — parois multicouches, avec validation des épaisseurs et présets de résistances superficielles |
| `thermibat.thermal` | `resistance_totale`, `transmittance`, `ThermalBridge`, `evaluer_paroi`, `Thresholds` — calculs thermiques et seuils |
| `thermibat.reporting` | `tableau_recapitulatif`, `graphique_barres`, `graphique_composition`, `exporter_csv`, `exporter_excel` |
| `thermibat.examples` | `build_example_walls` — 5 parois d'exemple prêtes à l'emploi |

Voir [GLOSSAIRE.md](GLOSSAIRE.md) pour le détail des symboles et unités.

## Exemple d'utilisation

```python
from thermibat import (
    MaterialLibrary, Layer, Wall, ThermalBridge,
    evaluer_paroi, deperdition_totale, puissance_dissipee,
    RE2020_THRESHOLDS, tableau_recapitulatif, exporter_excel,
)

# 1. Charger la bibliothèque de matériaux
lib = MaterialLibrary.from_csv()  # utilise thermibat/data/materials.csv par défaut

# 2. Décrire une paroi multicouche (extérieur → intérieur)
mur = Wall.from_preset(
    "Mur béton + isolation intérieure",
    [
        Layer(lib.get("Enduit ciment"), 0.015),
        Layer(lib.get("Béton armé"), 0.20),
        Layer(lib.get("Laine de verre"), 0.12),
        Layer(lib.get("Plâtre"), 0.015),
    ],
    "mur",
)

# 3. Calculer les indicateurs thermiques
resultat = evaluer_paroi(mur)
print(resultat.R, resultat.U, resultat.dephasage_h)

# 4. Vérifier la conformité à un seuil (ici RE2020)
print(resultat.conforme_u(RE2020_THRESHOLDS["mur"]))

# 5. Ajouter des ponts thermiques et calculer les déperditions
ponts = [ThermalBridge("Liaison plancher", psi=0.35, length_m=12)]
H_total = deperdition_totale(mur, surface_m2=15, bridges=ponts)
print(puissance_dissipee(H_total, delta_T=20))

# 6. Tableau récapitulatif et export
df = tableau_recapitulatif([resultat], seuils={mur.nom: RE2020_THRESHOLDS["mur"]})
exporter_excel({"Résumé": df}, "resultats.xlsx")
```

## Seuils paramétrables

Les seuils RE2020/RT2012 par défaut (`RE2020_THRESHOLDS`, `RT2012_THRESHOLDS`)
sont de simples dictionnaires `{type_paroi: Thresholds}`. Pour utiliser vos
propres seuils, construisez vos propres objets `Thresholds` :

```python
from thermibat import Thresholds

mes_seuils = Thresholds(u_max=0.15, dephasage_min=10, inertie_forte=250)
resultat.conforme_u(mes_seuils)
```

## Limites du modèle

- Le déphasage/atténuation utilise un modèle semi-infini additif par couche
  (approximation courante pour une estimation rapide du confort d'été), pas
  un calcul dynamique complet par différences finies.
- Les ponts thermiques sont uniquement linéiques (ψ·L) ; les ponts
  ponctuels (χ) ne sont pas modélisés.

## Tests

```bash
uv run pytest -v
```

38 tests couvrant `materials`, `walls`, `thermal` et `reporting`, y compris
les 5 parois d'exemple de `thermibat.examples`.
