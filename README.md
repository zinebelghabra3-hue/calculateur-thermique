# Calculateur Thermique — Parois de Construction

Application Streamlit one-page pour calculer les performances thermiques d'une paroi multicouche.

## Installation

Avec `uv` (recommandé — installe aussi le package `thermibat` correctement) :

```bash
uv sync
```

Ou avec `pip` :

```bash
pip install -r requirements.txt
pip install -e .   # nécessaire pour que `import thermibat` fonctionne (tests inclus)
```

## Lancement

```bash
streamlit run app.py
# ou, avec uv :
uv run streamlit run app.py
```

## Utilisation

1. Saisissez un nom pour votre paroi
2. Choisissez le nombre de couches
3. Pour chaque couche : sélectionnez le matériau et entrez l'épaisseur en mètres
4. Les résultats s'affichent instantanément à droite
5. Téléchargez les résultats en CSV

## Paramètres calculés

| Paramètre | Unité | Description |
|---|---|---|
| R (Résistance) | m²·K/W | Résistance thermique totale (Rsi + couches + Rse) |
| U (Transmittance) | W/m²·K | 1/R — mesure les déperditions |
| Épaisseur | cm | Somme des couches |
| Masse surfacique | kg/m² | Poids par m² de paroi |
| Déphasage | h | Décalage temporel de l'onde thermique (confort été) |
| Atténuation | 0–1 | Réduction de l'amplitude thermique |

## Base de matériaux (25 matériaux)

Béton armé, béton cellulaire, brique pleine/creuse, pierre calcaire/meulière,
sapin, chêne, contreplaqué, laine de verre, laine de roche, PSE, XPS, PIR,
liège, chanvre, ouate de cellulose, fibre de bois, plâtre, enduit ciment,
mortier, carrelage, parquet chêne, PVC, verre.

## Structure

```
energy-tool/
├── app.py                    # Interface Streamlit (utilise calculator.py, indépendante de thermibat)
├── calculator.py              # Calculs thermiques historiques utilisés par app.py
├── thermibat/                # Package Python de calcul thermique (livrable, réutilisable hors Streamlit)
│   ├── materials.py          # Bibliothèque de matériaux (λ, ρ, Cp)
│   ├── walls.py               # Parois multicouches, validation des unités
│   ├── thermal.py             # R, U, ponts thermiques, inertie, déphasage, seuils
│   ├── reporting.py           # Tableaux, graphiques, exports CSV/Excel
│   ├── examples.py            # 5 parois d'exemple
│   ├── data/materials.csv     # Base de 25 matériaux
│   ├── README.md              # Documentation du package
│   └── GLOSSAIRE.md           # Symboles et unités
├── tests/                    # Tests pytest (≥10) du package thermibat
├── requirements.txt
├── pyproject.toml
└── README.md
```

Voir [thermibat/README.md](thermibat/README.md) pour la documentation détaillée
du package de calcul (utilisable indépendamment de l'app Streamlit) et
[thermibat/GLOSSAIRE.md](thermibat/GLOSSAIRE.md) pour le glossaire des
symboles et unités.

### Lancer les tests

```bash
uv run pytest -v
```
