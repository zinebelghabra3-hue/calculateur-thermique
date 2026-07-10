import streamlit as st
import pandas as pd
import altair as alt
import csv
import io
import math

from calculator import Material, calculate_wall

st.set_page_config(page_title="Calculateur Thermique", page_icon="🏗️", layout="wide")
st.title("🏗️ Calculateur Thermique — Parois de Construction")
st.markdown("Configurez vos 5 assemblages → résultats, graphiques et export Excel")

# ── Constantes ─────────────────────────────────────────────────────────────────

ASSEMBLAGE_CONFIG = {
    "Mur 1":        {"Rsi": 0.13, "Rse": 0.04, "icon": "🧱"},
    "Mur 2":        {"Rsi": 0.13, "Rse": 0.04, "icon": "🧱"},
    "Mur 3":        {"Rsi": 0.13, "Rse": 0.04, "icon": "🧱"},
    "Toiture":      {"Rsi": 0.10, "Rse": 0.04, "icon": "🏠"},
    "Plancher bas": {"Rsi": 0.17, "Rse": 0.04, "icon": "🏗️"},
}

ASSEM_COLORS_MAP = {
    "Mur 1":        "#2196F3",
    "Mur 2":        "#7B1FA2",
    "Mur 3":        "#009688",
    "Toiture":      "#FF9800",
    "Plancher bas": "#4CAF50",
}
ASSEM_SCALE = alt.Scale(
    domain=list(ASSEM_COLORS_MAP.keys()),
    range=list(ASSEM_COLORS_MAP.values()),
)

RE2020_U = {"Mur 1": 0.18, "Mur 2": 0.18, "Mur 3": 0.18, "Toiture": 0.12, "Plancher bas": 0.13}
RT2012_U = {"Mur 1": 0.36, "Mur 2": 0.36, "Mur 3": 0.36, "Toiture": 0.20, "Plancher bas": 0.27}
RE2020_R = {k: round(1 / v, 2) for k, v in RE2020_U.items()}
RT2012_R = {k: round(1 / v, 2) for k, v in RT2012_U.items()}

PALETTE = [
    "#E63946","#457B9D","#2A9D8F","#E9C46A","#F4A261",
    "#8ECAE6","#219EBC","#023047","#FFB703","#FB8500",
    "#606C38","#DDA15E","#BC6C25","#8338EC","#3A86FF",
    "#FF006E","#FB5607","#FFBE0B","#06D6A0","#118AB2",
    "#073B4C","#B5838D","#6D6875","#E5989B","#B08BAB",
]

DEFAULTS = {
    "Mur 1":        [("Enduit ciment",0.015),("Béton armé",0.20),("Laine de verre",0.10),("Plâtre",0.015)],
    "Mur 2":        [("Enduit ciment",0.015),("Brique creuse",0.20),("Chanvre",0.12),("Plâtre",0.015)],
    "Mur 3":        [("Enduit ciment",0.015),("Béton cellulaire",0.25),("Plâtre",0.015)],
    "Toiture":      [("Béton armé",0.15),("Laine de roche",0.20),("Plâtre",0.013)],
    "Plancher bas": [("Béton armé",0.20),("Polystyrène extrudé (XPS)",0.10),("Carrelage",0.010)],
}

# ── Chargement matériaux ───────────────────────────────────────────────────────

@st.cache_data
def load_materials():
    db = {}
    with open("materials.csv", "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            db[row["nom"]] = Material(
                nom=row["nom"], λ=float(row["λ"]),
                ρ=float(row["ρ"]), Cp=float(row["Cp"]),
            )
    return db

materials_db = load_materials()
material_names = sorted(materials_db.keys())
material_color_map = {n: PALETTE[i % len(PALETTE)] for i, n in enumerate(material_names)}

# ── Saisie des couches ─────────────────────────────────────────────────────────

def input_couches(assem_name):
    kp = assem_name.replace(" ", "_").lower()
    defs = DEFAULTS[assem_name]
    num = st.number_input("Nombre de couches :", min_value=1, max_value=10,
                          value=len(defs), step=1, key=f"{kp}_num")
    couches = []
    for i in range(int(num)):
        def_mat = defs[i][0] if i < len(defs) else material_names[0]
        def_ep  = float(defs[i][1]) if i < len(defs) else 0.10
        mat_idx = material_names.index(def_mat) if def_mat in material_names else 0
        c1, c2 = st.columns([2, 1])
        with c1:
            mat_name = st.selectbox(f"Couche {i+1} :", material_names,
                                    index=mat_idx, key=f"{kp}_mat_{i}")
        with c2:
            ep = st.number_input("Épais. (m) :", min_value=0.001, max_value=2.0,
                                 value=def_ep, step=0.01, format="%.3f", key=f"{kp}_ep_{i}")
        mat = materials_db[mat_name]
        couches.append((mat, ep))
        st.caption(f"λ={mat.λ} · ρ={int(mat.ρ)} · R={round(ep/mat.λ,3)} m²·K/W")
    return couches

# ── Onglets de saisie ─────────────────────────────────────────────────────────

st.markdown("### 📥 Configuration des assemblages")

# ── Noms personnalisés des parois ──────────────────────────────────────────────
_nc = st.columns(5)
nom_mur1 = _nc[0].text_input("🧱 Nom Mur 1", value="Mur BA + isolation int.",    key="n_m1")
nom_mur2 = _nc[1].text_input("🧱 Nom Mur 2", value="Mur brique + chanvre",        key="n_m2")
nom_mur3 = _nc[2].text_input("🧱 Nom Mur 3", value="Béton cellulaire (monomur)", key="n_m3")
nom_tor  = _nc[3].text_input("🏠 Nom Toiture", value="Toiture terrasse",           key="n_to")
nom_plb  = _nc[4].text_input("🏗️ Nom Plancher", value="Plancher sur terre-plein", key="n_pb")
WALL_NAMES = {
    "Mur 1": nom_mur1, "Mur 2": nom_mur2, "Mur 3": nom_mur3,
    "Toiture": nom_tor, "Plancher bas": nom_plb,
}

tabs_in = st.tabs(["🧱 Mur 1","🧱 Mur 2","🧱 Mur 3","🏠 Toiture","🏗️ Plancher bas"])
couches_dict = {}
for tab, aname in zip(tabs_in, ASSEMBLAGE_CONFIG.keys()):
    with tab:
        couches_dict[aname] = input_couches(aname)

# ── Calculs ────────────────────────────────────────────────────────────────────

DEFAULT_SURF_R = 0.13 + 0.04
all_results = {}
for name, couches in couches_dict.items():
    if not couches:
        continue
    cfg = ASSEMBLAGE_CONFIG[name]
    res = dict(calculate_wall(couches))
    # Ajustement résistances superficielles propres à chaque type
    delta = (cfg["Rsi"] + cfg["Rse"]) - DEFAULT_SURF_R
    r_adj = round(res["R_total"] + delta, 2)
    res["R_total"] = r_adj
    res["U"] = round(1 / r_adj, 3) if r_adj > 0 else 0
    # Champs manquants dans les anciennes versions de calculator.py
    if "inertie" not in res:
        res["inertie"] = round(sum(m.ρ * m.Cp * e for m, e in couches), 0)
    if "déphasage" not in res:
        total_cap = max(sum(m.ρ * m.Cp * e for m, e in couches), 1)
        res["déphasage"] = round(
            sum((m.ρ * m.Cp * e) * (10 if m.λ > 0.5 else 2) for m, e in couches) / total_cap, 1
        )
    if "atténuation" not in res:
        res["atténuation"] = round(1 - min(0.99, res["inertie"] / 600000), 4)
    all_results[name] = res

names = [n for n in ASSEMBLAGE_CONFIG if n in all_results]

# ── Vue d'ensemble ─────────────────────────────────────────────────────────────

st.divider()
st.markdown("### 📊 Vue d'ensemble")
ov_cols = st.columns(5)
for i, (aname, cfg) in enumerate(ASSEMBLAGE_CONFIG.items()):
    with ov_cols[i]:
        st.markdown(f"**{cfg['icon']} {aname}**")
        st.caption(WALL_NAMES.get(aname, ""))
        if aname in all_results:
            res = all_results[aname]
            u_ok   = res["U"]         <= RE2020_U[aname]
            dep_ok = res["déphasage"] >= 8
            st.metric("U (W/m²·K)", res["U"],
                      delta="✅ RE2020" if u_ok else "⚠️ hors RE2020",
                      delta_color="normal" if u_ok else "inverse")
            st.metric("R (m²·K/W)", res["R_total"])
            st.metric("Déphasage", f"{res['déphasage']} h",
                      delta="✅ ≥8h" if dep_ok else "⚠️ <8h",
                      delta_color="normal" if dep_ok else "inverse")
        else:
            st.info("Aucune couche")

# ── Paramètres de calcul ───────────────────────────────────────────────────────

st.divider()
st.markdown("### 🔢 Paramètres de calcul thermique")

pc1, pc2 = st.columns(2)
with pc1:
    S_paroi = st.number_input("Surface de paroi S (m²) :", min_value=0.1, value=10.0, step=0.5)
with pc2:
    delta_T = st.number_input("Écart de température ΔT = Ti − Te (K) :", min_value=0.0, value=20.0, step=1.0)

HP_T = 0.0
pt_rows_data = []
with st.expander("🌡️ Ponts thermiques linéiques — HP_T = Σ ψⱼ × Lⱼ"):
    st.markdown("La contribution des ponts thermiques linéiques est intégrée selon : **HP_T = Σ ψⱼ × Lⱼ**")
    n_pt = st.number_input("Nombre de ponts thermiques :", min_value=0, max_value=10, value=2, step=1)
    for j in range(int(n_pt)):
        c1, c2, c3 = st.columns([2, 1, 1])
        with c1:
            pt_nm = st.text_input("Désignation :", value=f"Pont thermique {j+1}", key=f"pt_n_{j}")
        with c2:
            psi = st.number_input("ψ (W/m·K) :", min_value=0.0, value=0.10, step=0.01, format="%.3f", key=f"psi_{j}")
        with c3:
            Lj = st.number_input("L (m) :", min_value=0.0, value=10.0, step=1.0, key=f"Lj_{j}")
        hp = round(psi * Lj, 3)
        HP_T += hp
        pt_rows_data.append({"Désignation": pt_nm, "ψ (W/m·K)": psi, "L (m)": Lj, "ψ×L (W/K)": hp})
    HP_T = round(HP_T, 3)
    if pt_rows_data:
        st.dataframe(pd.DataFrame(pt_rows_data), width="stretch", hide_index=True)
    st.metric("HP_T total", f"{HP_T} W/K")

# ── Tableau récapitulatif ──────────────────────────────────────────────────────

st.divider()
st.markdown("### 📋 Tableau récapitulatif des performances thermiques")

summary_rows = []
for n in names:
    res = all_results[n]
    H_p = round(res["U"] * S_paroi, 3)
    H_t = round(H_p + HP_T, 3)
    summary_rows.append({
        "Assemblage":          n,
        "R (m²·K/W)":         res["R_total"],
        "U (W/m²·K)":         res["U"],
        f"H paroi S={S_paroi}m² (W/K)":  H_p,
        "HP_T ponts (W/K)":   HP_T,
        "H total (W/K)":      H_t,
        f"Puissance ΔT={delta_T}K (W)": round(H_t * delta_T, 1),
        "Épaisseur (cm)":     round(res["épaisseur"] * 100, 1),
        "Masse (kg/m²)":      res["masse"],
        "Inertie (kJ/m²·K)": round(res["inertie"] / 1000, 1),
        "Déphasage (h)":      res["déphasage"],
        "Atténuation":        res["atténuation"],
        "RE2020 U":           "✅" if res["U"] <= RE2020_U[n] else "❌",
        "Déphasage 8h":       "✅" if res["déphasage"] >= 8 else "❌",
    })

df_summary = pd.DataFrame(summary_rows)
st.dataframe(df_summary, width="stretch", hide_index=True)

# ── Relations de calcul ────────────────────────────────────────────────────────

with st.expander("📐 Relations de calcul — Toutes les formules thermiques"):
    st.markdown("""
    ### Paramètres de base
    | Paramètre | Symbole | Relation | Unité |
    |---|---|---|---|
    | **Résistance thermique couche i** | Rᵢ | eᵢ / λᵢ | m²·K/W |
    | **Résistance totale** | R | Σ(eᵢ/λᵢ) + Rsi + Rse | m²·K/W |
    | **Transmittance thermique** | U | 1 / R | W/m²·K |
    | **Masse surfacique** | ms | Σ(ρᵢ × eᵢ) | kg/m² |
    | **Inertie thermique** | I | Σ(ρᵢ × Cpᵢ × eᵢ) | J/m²·K |

    ### Déperditions thermiques
    | Paramètre | Symbole | Relation | Unité |
    |---|---|---|---|
    | **Coefficient de déperdition paroi** | H | U × S | W/K |
    | **Ponts thermiques linéiques** | HP_T | Σ ψⱼ × Lⱼ | W/K |
    | **Coefficient de déperdition total** | H_total | H + HP_T | W/K |
    | **Puissance thermique dissipée** | Φ | H_total × ΔT | W |

    ### Comportement dynamique (onde thermique diurne — T = 86 400 s)
    | Paramètre | Symbole | Relation | Unité |
    |---|---|---|---|
    | **Pulsation** | ω | 2π / T | rad/s |
    | **Profondeur de pénétration couche i** | δᵢ | √(2 αᵢ / ω) | m |
    | **Épaisseur réduite cumulée** | ξ | Σ(eᵢ / δᵢ) | — |
    | **Déphasage thermique** | φ | ξ × T / (2π × 3600) | h |
    | **Facteur d'atténuation** | A | exp(−ξ) | — |

    ### Propriétés physiques des matériaux
    | Paramètre | Symbole | Relation | Unité |
    |---|---|---|---|
    | **Diffusivité thermique** | α | λ / (ρ Cp) | m²/s |
    | **Effusivité thermique** | b | √(λ ρ Cp) | J/m²·K·√s |
    | **Capacité thermique volumique** | Cvol | ρ × Cp | kJ/m³·K |

    ### Sensibilité de U à l'épaisseur d'une couche
    | Relation | Signification |
    |---|---|
    | ΔU ≈ −U² × (Δeᵢ / λᵢ) | Réduction de U pour une épaisseur supplémentaire Δeᵢ |
    | ΔU pour +1cm ≈ U² × 0.01 / λᵢ | Plus λᵢ est petit, plus la couche est efficace par cm |

    > **Symboles** : eᵢ = épaisseur (m) · λᵢ = conductivité (W/m·K) · ρᵢ = masse volumique (kg/m³) · Cpᵢ = chaleur spécifique (J/kg·K)
    > Rsi = résistance superficielle intérieure · Rse = résistance superficielle extérieure
    > S = surface de la paroi (m²) · ΔT = Ti − Te (K) · ψⱼ = coefficient linéique pont j (W/m·K) · Lⱼ = longueur pont j (m)
    """)

# ── Helpers graphiques ─────────────────────────────────────────────────────────

if not all_results:
    st.warning("Configurez au moins un assemblage pour voir les graphiques.")
    st.stop()

st.divider()
st.markdown("### 📈 Graphiques comparatifs")

def make_bars(df, y_field, y_title, fmt=".2f"):
    """Barres sans valeurs affichées, tooltip actif."""
    return alt.Chart(df).mark_bar(
        cornerRadiusTopLeft=4, cornerRadiusTopRight=4
    ).encode(
        x=alt.X("Assemblage:N", title="",
                axis=alt.Axis(labelAngle=-20, labelFontSize=11, labelLimit=120)),
        y=alt.Y(f"{y_field}:Q", title=y_title),
        color=alt.Color("Assemblage:N", scale=ASSEM_SCALE, legend=None),
        tooltip=["Assemblage:N", alt.Tooltip(f"{y_field}:Q", title=y_title, format=fmt)],
    )

def hrule(y_val, color="#E63946"):
    return (alt.Chart(pd.DataFrame({"y": [y_val]}))
            .mark_rule(strokeDash=[5, 3], color=color, strokeWidth=2)
            .encode(y="y:Q"))

def threshold_lines(df_refs):
    return (
        alt.Chart(df_refs)
        .mark_line(point=alt.OverlayMarkDef(filled=True, size=80), strokeWidth=2)
        .encode(
            x=alt.X("Assemblage:N", axis=alt.Axis(labelAngle=-20)),
            y="Seuil:Q",
            color=alt.Color("Norme:N",
                scale=alt.Scale(domain=["RE2020","RT2012"], range=["#E63946","#FF9800"]),
                legend=alt.Legend(title="Seuil", orient="top-right")),
            tooltip=["Norme:N","Assemblage:N", alt.Tooltip("Seuil:Q", format=".2f")],
        )
    )

def show_interp(df):
    st.dataframe(df, width="stretch", hide_index=True)

# ── Fonctions d'interprétation ─────────────────────────────────────────────────

def lbl_u(u, n):
    re, rt = RE2020_U.get(n, 0.18), RT2012_U.get(n, 0.36)
    if u <= re:  return f"✅ Excellent — conforme RE2020 (≤ {re})"
    if u <= rt:  return f"⚠️ Passable — conforme RT2012 (≤ {rt}) mais hors RE2020"
    return       f"❌ Insuffisant — dépasse RT2012 (> {rt})"

def lbl_r(r, n):
    re_r, rt_r = RE2020_R.get(n, 5.55), RT2012_R.get(n, 2.78)
    if r >= re_r: return f"✅ Excellent — dépasse RE2020 (≥ {re_r} m²·K/W)"
    if r >= rt_r: return f"⚠️ Passable — atteint RT2012 (≥ {rt_r}) mais hors RE2020"
    return        f"❌ Insuffisant — inférieur à RT2012 (< {rt_r} m²·K/W)"

def lbl_inertie(v):
    if v >= 200: return "✅ Forte inertie — excellent amortissement thermique en été"
    if v >= 100: return "✅ Inertie significative — bon comportement thermique"
    if v >= 50:  return "⚠️ Inertie modérée — confort estival limité"
    return       "❌ Faible inertie — peu adapté aux fortes chaleurs"

def lbl_masse(v):
    if v >= 350: return "✅ Très lourde — excellente inertie"
    if v >= 150: return "✅ Paroi lourde — bonne inertie (≥ 150 kg/m²)"
    if v >= 50:  return "⚠️ Paroi légère — inertie limitée"
    return       "❌ Très légère — construction sèche"

def lbl_att(v):
    if v < 0.1:  return "✅ Excellent — atténuation quasi-totale (< 0.1)"
    if v < 0.3:  return "✅ Bonne atténuation (< 0.3)"
    if v < 0.5:  return "⚠️ Correcte — objectif 0.5 à la limite"
    if v < 0.8:  return "⚠️ Insuffisante — confort d'été limité"
    return       "❌ Très faible — surchauffe estivale probable"

def lbl_dep(v):
    if v >= 12: return "✅ Excellent — déphasage très élevé (≥ 12h)"
    if v >= 8:  return "✅ Bon — objectif 8h atteint"
    if v >= 5:  return "⚠️ Insuffisant — déphasage < 8h"
    return      "❌ Faible — confort estival insuffisant (< 5h)"

# ─────────────────────────────────────────────────────────────────────────────
# 1. Visualisation des couches (rectangles agrandis)
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("#### 🏗️ Visualisation des couches par assemblage")

layer_rows = []
for aname in names:
    base = 0.0
    for mat, ep in couches_dict[aname]:
        ep_cm = round(ep * 100, 3)
        layer_rows.append({
            "Assemblage": aname, "Matériau": mat.nom,
            "Début": base, "Fin": round(base + ep_cm, 3),
            "ep_cm": ep_cm, "lam": mat.λ,
            "rho": int(mat.ρ), "R_c": round(ep / mat.λ, 3),
        })
        base += ep_cm

df_layers = pd.DataFrame(layer_rows)
unique_mats = sorted(df_layers["Matériau"].unique())
mat_scale = alt.Scale(domain=unique_mats,
                      range=[material_color_map[m] for m in unique_mats])

chart_layers = (
    alt.Chart(df_layers)
    .mark_bar(stroke="white", strokeWidth=2)
    .encode(
        x=alt.X("Début:Q", title="Épaisseur cumulée (cm) — extérieur → intérieur"),
        x2="Fin:Q",
        y=alt.Y("Assemblage:N", title="", sort=names),
        color=alt.Color("Matériau:N", scale=mat_scale,
                        legend=alt.Legend(title="", orient="bottom",
                                          columns=4, labelLimit=230, symbolSize=150)),
        tooltip=[
            "Assemblage:N", "Matériau:N",
            alt.Tooltip("ep_cm:Q", title="Épaisseur (cm)", format=".2f"),
            alt.Tooltip("lam:Q",   title="λ (W/m·K)"),
            alt.Tooltip("R_c:Q",   title="R couche (m²·K/W)"),
        ],
    )
    .properties(height=450)          # ← rectangles agrandis
)
st.altair_chart(chart_layers, width="stretch")

with st.expander("💬 Interprétation — Composition des parois"):
    st.markdown("""
    Ce graphique visualise la composition de chaque assemblage **de l'extérieur (gauche) vers l'intérieur (droite)**.

    | Type | Rôle thermique |
    |---|---|
    | **Matériaux lourds** (béton, brique, pierre) | Inertie thermique — stockage de chaleur |
    | **Isolants** (laine, polystyrène, chanvre, liège) | Réduction des déperditions — R élevé |
    | **Finitions** (plâtre, enduit) | Protection de surface, faible contribution thermique |

    > **Conseil** : positionner l'isolant **côté extérieur** permet de maintenir l'inertie du matériau lourd du côté intérieur, améliorant le confort d'été.
    """)

# ─────────────────────────────────────────────────────────────────────────────
# 2 & 3. Transmittance U et Résistance R
# ─────────────────────────────────────────────────────────────────────────────
col_u, col_r = st.columns(2)

with col_u:
    st.markdown("#### 🌡️ Transmittance U (W/m²·K)")
    df_u = pd.DataFrame([{"Assemblage": n, "U": all_results[n]["U"]} for n in names])
    df_u_refs = pd.DataFrame(
        [{"Assemblage": n, "Seuil": RE2020_U[n], "Norme": "RE2020"} for n in names] +
        [{"Assemblage": n, "Seuil": RT2012_U[n], "Norme": "RT2012"} for n in names]
    )
    chart_u = (
        alt.layer(make_bars(df_u, "U", "U (W/m²·K)", ".3f"), threshold_lines(df_u_refs))
        .properties(height=320,
                    title=alt.TitleParams(text="Transmittance U", subtitle="↓ Plus bas = meilleur isolant"))
        .resolve_scale(color="independent")
    )
    st.altair_chart(chart_u, width="stretch")
    with st.expander("💬 Interprétation — Transmittance U"):
        show_interp(pd.DataFrame([
            {"Assemblage": n, "U (W/m²·K)": all_results[n]["U"],
             "Seuil RE2020": RE2020_U[n], "Seuil RT2012": RT2012_U[n],
             "Interprétation": lbl_u(all_results[n]["U"], n)}
            for n in names
        ]))
        st.caption("U = 1/R. Mesure les déperditions par unité de surface et de degré. "
                   "Plus U est bas, meilleure est l'isolation. RE2020 impose des seuils plus exigeants que RT2012.")

with col_r:
    st.markdown("#### 🛡️ Résistance thermique R (m²·K/W)")
    df_r = pd.DataFrame([{"Assemblage": n, "R": all_results[n]["R_total"]} for n in names])
    df_r_refs = pd.DataFrame(
        [{"Assemblage": n, "Seuil": RE2020_R[n], "Norme": "RE2020"} for n in names] +
        [{"Assemblage": n, "Seuil": RT2012_R[n], "Norme": "RT2012"} for n in names]
    )
    chart_r = (
        alt.layer(make_bars(df_r, "R", "R (m²·K/W)", ".2f"), threshold_lines(df_r_refs))
        .properties(height=320,
                    title=alt.TitleParams(text="Résistance R", subtitle="↑ Plus haut = meilleur isolant"))
        .resolve_scale(color="independent")
    )
    st.altair_chart(chart_r, width="stretch")
    with st.expander("💬 Interprétation — Résistance R"):
        show_interp(pd.DataFrame([
            {"Assemblage": n, "R (m²·K/W)": all_results[n]["R_total"],
             "Seuil RE2020": RE2020_R[n], "Seuil RT2012": RT2012_R[n],
             "Interprétation": lbl_r(all_results[n]["R_total"], n)}
            for n in names
        ]))
        st.caption("R = Σ(eᵢ/λᵢ) + Rsi + Rse. La résistance est additive : "
                   "chaque couche d'isolant supplémentaire améliore R proportionnellement à son épaisseur.")

# ─────────────────────────────────────────────────────────────────────────────
# 4 & 5. Inertie et Masse
# ─────────────────────────────────────────────────────────────────────────────
col_i, col_m = st.columns(2)

with col_i:
    st.markdown("#### 🏋️ Score d'inertie (kJ/m²·K)")
    df_i = pd.DataFrame([
        {"Assemblage": n, "Inertie": round(all_results[n]["inertie"] / 1000, 1)} for n in names
    ])
    chart_i = (
        alt.layer(make_bars(df_i, "Inertie", "kJ/m²·K", ".1f"),
                  hrule(50, "#FF9800"), hrule(200, "#E63946"))
        .properties(height=320,
                    title=alt.TitleParams(text="Score d'inertie thermique",
                                          subtitle="Orange: faible < 50 kJ | Rouge: seuil forte 200 kJ/m²·K"))
    )
    st.altair_chart(chart_i, width="stretch")
    with st.expander("💬 Interprétation — Inertie thermique"):
        show_interp(pd.DataFrame([
            {"Assemblage": n, "Inertie (kJ/m²·K)": round(all_results[n]["inertie"]/1000, 1),
             "Interprétation": lbl_inertie(round(all_results[n]["inertie"]/1000, 1))}
            for n in names
        ]))
        st.caption("Inertie = Σ(ρᵢ·Cpᵢ·eᵢ) en J/m²·K. Mesure la capacité volumique de stockage thermique. "
                   "Une forte inertie amortit les variations de température journalières.")

with col_m:
    st.markdown("#### ⚖️ Masse surfacique (kg/m²)")
    df_m = pd.DataFrame([{"Assemblage": n, "Masse": all_results[n]["masse"]} for n in names])
    chart_m = (
        alt.layer(make_bars(df_m, "Masse", "kg/m²", ".0f"), hrule(150, "#4CAF50"))
        .properties(height=320,
                    title=alt.TitleParams(text="Masse surfacique",
                                          subtitle="Vert: seuil paroi lourde = 150 kg/m²"))
    )
    st.altair_chart(chart_m, width="stretch")
    with st.expander("💬 Interprétation — Masse surfacique"):
        show_interp(pd.DataFrame([
            {"Assemblage": n, "Masse (kg/m²)": all_results[n]["masse"],
             "Interprétation": lbl_masse(all_results[n]["masse"])}
            for n in names
        ]))
        st.caption("Masse = Σ(ρᵢ·eᵢ) en kg/m². Une paroi lourde (≥ 150 kg/m²) amortit mieux "
                   "les variations thermiques journalières et améliore le confort estival.")

# ─────────────────────────────────────────────────────────────────────────────
# 6 & 7. Atténuation et Déphasage
# ─────────────────────────────────────────────────────────────────────────────
col_a, col_d = st.columns(2)

with col_a:
    st.markdown("#### 📉 Facteur d'atténuation thermique")
    df_a = pd.DataFrame([{"Assemblage": n, "Att": all_results[n]["atténuation"]} for n in names])
    chart_a = (
        alt.layer(make_bars(df_a, "Att", "Atténuation (0 → 1)", ".3f"), hrule(0.5, "#E63946"))
        .properties(height=320,
                    title=alt.TitleParams(text="Facteur d'atténuation",
                                          subtitle="↓ Plus bas = meilleur | Rouge: objectif < 0.5"))
    )
    st.altair_chart(chart_a, width="stretch")
    with st.expander("💬 Interprétation — Facteur d'atténuation"):
        show_interp(pd.DataFrame([
            {"Assemblage": n, "Atténuation": all_results[n]["atténuation"],
             "Interprétation": lbl_att(all_results[n]["atténuation"])}
            for n in names
        ]))
        st.caption("L'atténuation mesure la réduction de l'amplitude thermique : "
                   "0 = onde complètement amortie (idéal), 1 = aucune atténuation.")

with col_d:
    st.markdown("#### ⏱️ Déphasage thermique (h)")
    df_d = pd.DataFrame([{"Assemblage": n, "Dep": all_results[n]["déphasage"]} for n in names])
    chart_d = (
        alt.layer(make_bars(df_d, "Dep", "Déphasage (h)", ".1f"), hrule(8, "#E63946"))
        .properties(height=320,
                    title=alt.TitleParams(text="Déphasage thermique",
                                          subtitle="↑ Plus haut = meilleur confort été | Rouge: objectif 8h"))
    )
    st.altair_chart(chart_d, width="stretch")
    with st.expander("💬 Interprétation — Déphasage thermique"):
        show_interp(pd.DataFrame([
            {"Assemblage": n, "Déphasage (h)": all_results[n]["déphasage"],
             "Interprétation": lbl_dep(all_results[n]["déphasage"])}
            for n in names
        ]))
        st.caption("Le déphasage indique combien d'heures l'onde de chaleur met à traverser la paroi. "
                   "Objectif > 8h : la chaleur de midi n'arrive à l'intérieur que le soir ou la nuit.")

# ─────────────────────────────────────────────────────────────────────────────
# 8. Déperditions thermiques  H = U×S + HP_T   Φ = H × ΔT
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("#### 🔥 Déperditions thermiques — H et puissance dissipée")

dep_rows = []
pui_rows = []
for n in names:
    H_p = round(all_results[n]["U"] * S_paroi, 3)
    H_t = round(H_p + HP_T, 3)
    pui = round(H_t * delta_T, 1)
    dep_rows.append({"Assemblage": n, "Composante": "H paroi  (U × S)", "H (W/K)": H_p})
    dep_rows.append({"Assemblage": n, "Composante": "HP_T ponts thermiques", "H (W/K)": HP_T})
    pui_rows.append({"Assemblage": n, "Puissance (W)": pui, "H_total (W/K)": H_t})

df_dep   = pd.DataFrame(dep_rows)
df_pui   = pd.DataFrame(pui_rows)

dep_color_scale = alt.Scale(
    domain=["H paroi  (U × S)", "HP_T ponts thermiques"],
    range=["#2196F3", "#FF9800"]
)

col_dep, col_pui = st.columns(2)
with col_dep:
    chart_dep = (
        alt.Chart(df_dep)
        .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
        .encode(
            x=alt.X("Assemblage:N", title="",
                    axis=alt.Axis(labelAngle=-20, labelFontSize=11, labelLimit=130)),
            y=alt.Y("H (W/K):Q", title="H (W/K)", stack=True),
            color=alt.Color("Composante:N", scale=dep_color_scale,
                            legend=alt.Legend(title="", orient="top-left",
                                              labelFontSize=11, symbolSize=130)),
            order=alt.Order("Composante:N", sort="descending"),
            tooltip=["Assemblage:N", "Composante:N",
                     alt.Tooltip("H (W/K):Q", format=".3f", title="H (W/K)")],
        )
        .properties(height=320,
                    title=alt.TitleParams(
                        text="Coefficient de déperdition H (W/K)",
                        subtitle="Bleu = U × S  |  Orange = Σψⱼ·Lⱼ  (ponts thermiques)"))
    )
    st.altair_chart(chart_dep, width="stretch")

with col_pui:
    chart_pui = (
        alt.Chart(df_pui)
        .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
        .encode(
            x=alt.X("Assemblage:N", title="",
                    axis=alt.Axis(labelAngle=-20, labelFontSize=11, labelLimit=130)),
            y=alt.Y("Puissance (W):Q", title="Puissance Φ (W)"),
            color=alt.Color("Assemblage:N", scale=ASSEM_SCALE, legend=None),
            tooltip=["Assemblage:N",
                     alt.Tooltip("H_total (W/K):Q", format=".3f", title="H_total (W/K)"),
                     alt.Tooltip("Puissance (W):Q", format=".1f", title="Φ (W)")],
        )
        .properties(height=320,
                    title=alt.TitleParams(
                        text=f"Puissance dissipée Φ (W)",
                        subtitle=f"Φ = H_total × ΔT = H_total × {delta_T} K"))
    )
    st.altair_chart(chart_pui, width="stretch")

with st.expander("💬 Interprétation — Déperditions thermiques"):
    dep_interp_rows = []
    for n in names:
        H_p = round(all_results[n]["U"] * S_paroi, 3)
        H_t = round(H_p + HP_T, 3)
        pui = round(H_t * delta_T, 1)
        if H_t < 1:
            interp = "✅ Excellent — déperditions très faibles"
        elif H_t < 3:
            interp = "✅ Bon — niveau conforme aux bâtiments basse énergie"
        elif H_t < 6:
            interp = "⚠️ Moyen — des améliorations possibles sur l'isolation ou les ponts thermiques"
        else:
            interp = "❌ Élevé — paroi peu performante, isolation insuffisante"
        dep_interp_rows.append({
            "Assemblage": n, "H paroi (W/K)": H_p,
            "HP_T ponts (W/K)": HP_T, "H total (W/K)": H_t,
            f"Φ (W) ΔT={delta_T}K": pui, "Interprétation": interp,
        })
    show_interp(pd.DataFrame(dep_interp_rows))
    st.caption(
        "H = U × S : déperditions surfaciques. HP_T = Σ ψⱼ·Lⱼ : déperditions par ponts thermiques. "
        f"Φ = (H + HP_T) × ΔT : puissance perdue à ΔT = {delta_T} K. "
        "Unités : W/K pour H (flux par degré), W pour la puissance totale."
    )

# ─────────────────────────────────────────────────────────────────────────────
# 9. Analyse de sensibilité thermique
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("#### 🔍 Analyse de sensibilité — Contribution au R et impact par couche")

sens_r_rows = []   # % de R total par couche
sens_du_rows = []  # ΔU pour +1cm par couche

for n in names:
    U_n = all_results[n]["U"]
    R_layers = [(mat.nom, ep / mat.λ, mat.λ) for mat, ep in couches_dict[n]]
    R_sum = sum(r for _, r, _ in R_layers) or 1.0
    for mat_nom, R_c, lam in R_layers:
        pct = round(R_c / R_sum * 100, 1)
        dU  = round(U_n ** 2 * 0.01 / lam, 5)   # |ΔU| si +1cm
        sens_r_rows.append({"Assemblage": n, "Matériau": mat_nom,
                             "R couche (m²·K/W)": round(R_c, 3), "% R total": pct})
        sens_du_rows.append({"Assemblage": n, "Matériau": mat_nom,
                              "λ (W/m·K)": lam,
                              "ΔU pour +1cm (W/m²·K)": dU})

df_sens_r  = pd.DataFrame(sens_r_rows)
df_sens_du = pd.DataFrame(sens_du_rows)

# Étiquette combinée pour le graphe horizontal
df_sens_du = df_sens_du.copy()
df_sens_du["label"] = df_sens_du["Assemblage"] + " — " + df_sens_du["Matériau"]
sorted_labels = (
    df_sens_du.sort_values("ΔU pour +1cm (W/m²·K)", ascending=True)["label"].tolist()
)

col_sr, col_du = st.columns(2)

with col_sr:
    unique_mats_s = sorted(df_sens_r["Matériau"].unique())
    mat_scale_s   = alt.Scale(domain=unique_mats_s,
                               range=[material_color_map[m] for m in unique_mats_s])
    chart_sens_r = (
        alt.Chart(df_sens_r)
        .mark_bar(stroke="white", strokeWidth=1)
        .encode(
            x=alt.X("Assemblage:N", title="",
                    axis=alt.Axis(labelAngle=-20, labelFontSize=11, labelLimit=130)),
            y=alt.Y("% R total:Q", title="% de R total des couches", stack=True),
            color=alt.Color("Matériau:N", scale=mat_scale_s,
                            legend=alt.Legend(title="", orient="bottom",
                                              columns=3, labelLimit=200, symbolSize=120)),
            order=alt.Order("Matériau:N", sort="ascending"),
            tooltip=["Assemblage:N", "Matériau:N",
                     alt.Tooltip("% R total:Q", format=".1f", title="% R"),
                     alt.Tooltip("R couche (m²·K/W):Q", format=".3f")],
        )
        .properties(height=320,
                    title=alt.TitleParams(
                        text="Contribution de chaque couche au R total",
                        subtitle="100 % = R des couches seules (hors résistances superficielles)"))
    )
    st.altair_chart(chart_sens_r, width="stretch")

with col_du:
    chart_du = (
        alt.Chart(df_sens_du)
        .mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
        .encode(
            y=alt.Y("label:N", sort=sorted_labels, title="",
                    axis=alt.Axis(labelFontSize=10, labelLimit=260)),
            x=alt.X("ΔU pour +1cm (W/m²·K):Q",
                    title="Réduction de U si +1cm (W/m²·K)"),
            color=alt.Color("Assemblage:N", scale=ASSEM_SCALE,
                            legend=alt.Legend(title="Assemblage", orient="top-right")),
            tooltip=["Assemblage:N", "Matériau:N",
                     alt.Tooltip("ΔU pour +1cm (W/m²·K):Q", format=".5f",
                                 title="ΔU/+1cm"),
                     alt.Tooltip("λ (W/m·K):Q", format=".3f")],
        )
        .properties(height=max(280, len(df_sens_du) * 26),
                    title=alt.TitleParams(
                        text="Sensibilité de U : gain si +1cm par couche",
                        subtitle="↑ Plus haut = couche la plus efficace par cm ajouté"))
    )
    st.altair_chart(chart_du, width="stretch")

with st.expander("💬 Interprétation — Sensibilité et contribution au R"):
    st.markdown("""
    **Graphique gauche — Contribution au R total (%)** :
    Montre quelle couche contribue le plus à la résistance thermique totale.
    Une couche représentant > 60 % du R est dominante : c'est elle qui « fait » l'isolation.

    **Graphique droite — ΔU pour +1 cm de couche** :
    Mesure le gain thermique obtenu en ajoutant 1 cm à chaque couche.
    Relation : **ΔU ≈ U² × 0.01 / λᵢ**

    | λ bas | → couche isolante | → fort ΔU par cm → très efficace |
    |---|---|---|
    | λ haut | → couche structurale | → faible ΔU par cm → impact limité |

    > **Conseil d'optimisation** : épaissir en priorité la couche avec le plus grand ΔU/cm,
    > c'est-à-dire celle dont le λ est le plus faible (meilleur isolant).
    """)
    col_ta, col_tb = st.columns(2)
    with col_ta:
        st.caption("Contribution au R")
        show_interp(df_sens_r)
    with col_tb:
        st.caption("Sensibilité ΔU par cm")
        show_interp(df_sens_du[["Assemblage","Matériau","λ (W/m·K)","ΔU pour +1cm (W/m²·K)"]])

# ── Propriétés physiques des matériaux ────────────────────────────────────────

st.divider()
st.markdown("### 🔬 Propriétés physiques des matériaux")
st.markdown("""
| Propriété | Formule | Unité | Signification |
|---|---|---|---|
| **Diffusivité α** | λ / (ρ·Cp) | m²/s | Vitesse de propagation de la chaleur |
| **Effusivité e** | √(λ·ρ·Cp) | J/m²·K·√s | Capacité à absorber un choc thermique |
| **Capacité volumique Cvol** | ρ·Cp | kJ/m³·K | Énergie stockée par unité de volume et de température |
""")

mat_props = []
for mn in sorted(materials_db.keys()):
    m = materials_db[mn]
    mat_props.append({
        "Matériau": m.nom,
        "λ (W/m·K)": m.λ,
        "ρ (kg/m³)": int(m.ρ),
        "Cp (J/kg·K)": int(m.Cp),
        "α (×10⁻⁷ m²/s)": round(m.diffusivité * 1e7, 2),
        "e (J/m²·K·√s)": round(math.sqrt(m.λ * m.ρ * m.Cp), 1),
        "Cvol (kJ/m³·K)": round(m.ρ * m.Cp / 1000, 1),
    })
df_mat_props = pd.DataFrame(mat_props)
st.dataframe(df_mat_props, width="stretch", hide_index=True)

# ── Détail des couches + export ────────────────────────────────────────────────

st.divider()
st.markdown("### 🔍 Détail des couches")

detail_tabs = st.tabs([f"{ASSEMBLAGE_CONFIG[n]['icon']} {n}" for n in ASSEMBLAGE_CONFIG.keys()])
couches_dfs = {}
for dtab, aname in zip(detail_tabs, ASSEMBLAGE_CONFIG.keys()):
    with dtab:
        couches = couches_dict[aname]
        if couches and aname in all_results:
            rows = [
                {
                    "N°": str(i + 1), "Matériau": mat.nom,
                    "Épais. (cm)": round(ep * 100, 2),
                    "λ": mat.λ, "ρ": int(mat.ρ), "Cp": int(mat.Cp),
                    "R (m²·K/W)": round(ep / mat.λ, 3),
                    "Masse (kg/m²)": round(mat.ρ * ep, 1),
                    "Inertie (kJ/m²·K)": round(mat.ρ * mat.Cp * ep / 1000, 2),
                }
                for i, (mat, ep) in enumerate(couches)
            ]
            res = all_results[aname]
            rows.append({
                "N°": "TOTAL", "Matériau": "—",
                "Épais. (cm)": round(res["épaisseur"] * 100, 1),
                "λ": None, "ρ": None, "Cp": None,
                "R (m²·K/W)": res["R_total"],
                "Masse (kg/m²)": res["masse"],
                "Inertie (kJ/m²·K)": round(res["inertie"] / 1000, 1),
            })
            df_c = pd.DataFrame(rows)
            couches_dfs[aname] = df_c
            st.dataframe(df_c, width="stretch", hide_index=True)
        else:
            st.info("Aucune couche configurée.")

# ── Export Excel multi-feuilles ────────────────────────────────────────────────

st.divider()
st.markdown("### 📊 Export des résultats")
exp_c1, exp_c2 = st.columns(2)

try:
    buf_xlsx = io.BytesIO()
    with pd.ExcelWriter(buf_xlsx, engine="openpyxl") as writer:
        df_summary.to_excel(writer, sheet_name="Résumé", index=False)
        for aname, df_c in couches_dfs.items():
            df_c.to_excel(writer, sheet_name=f"Couches_{aname}"[:31], index=False)
        df_mat_props.to_excel(writer, sheet_name="Matériaux", index=False)
        if pt_rows_data:
            pd.DataFrame(pt_rows_data).to_excel(writer, sheet_name="Ponts_thermiques", index=False)
        # Nouvelles feuilles
        df_dep_excel = pd.DataFrame([
            {"Assemblage": n,
             "Nom paroi": WALL_NAMES.get(n, n),
             "U (W/m²·K)": all_results[n]["U"],
             f"H paroi S={S_paroi}m² (W/K)": round(all_results[n]["U"] * S_paroi, 3),
             "HP_T ponts (W/K)": HP_T,
             "H total (W/K)": round(all_results[n]["U"] * S_paroi + HP_T, 3),
             f"Puissance ΔT={delta_T}K (W)": round((all_results[n]["U"]*S_paroi + HP_T)*delta_T, 1)}
            for n in names
        ])
        df_dep_excel.to_excel(writer, sheet_name="Déperditions", index=False)
        df_sens_r.to_excel(writer, sheet_name="Sensibilité_R", index=False)
        df_sens_du[["Assemblage","Matériau","λ (W/m·K)","ΔU pour +1cm (W/m²·K)"]].to_excel(
            writer, sheet_name="Sensibilité_ΔU", index=False)
    buf_xlsx.seek(0)
    with exp_c1:
        st.download_button(
            "📊 Télécharger Excel complet (.xlsx)",
            data=buf_xlsx,
            file_name="thermique_résultats.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
except Exception as e:
    with exp_c1:
        st.error(f"Excel : {e}")

buf_csv = io.StringIO()
df_summary.to_csv(buf_csv, index=False)
with exp_c2:
    st.download_button(
        "📥 CSV résumé",
        data=buf_csv.getvalue(),
        file_name="thermique_résumé.csv",
        mime="text/csv",
    )

# ── Pied de page ───────────────────────────────────────────────────────────────

st.divider()
st.markdown("""
### 📚 Référentiel — Seuils réglementaires France

| | Mur | Toiture | Plancher bas |
|---|---|---|---|
| **RE2020 — U max (W/m²·K)** | 0.18 | 0.12 | 0.13 |
| **RE2020 — R min (m²·K/W)** | 5.55 | 8.33 | 7.69 |
| **RT2012 — U max (W/m²·K)** | 0.36 | 0.20 | 0.27 |
| **Déphasage objectif** | > 8 h | > 8 h | > 8 h |
| **Inertie forte** | > 200 kJ/m²·K | > 200 kJ/m²·K | > 200 kJ/m²·K |

> Résistances superficielles incluses : Rsi (mur 0.13, toiture 0.10, plancher 0.17) + Rse = 0.04 m²·K/W
""")
