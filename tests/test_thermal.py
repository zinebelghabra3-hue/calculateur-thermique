import pytest

from thermibat.materials import Material
from thermibat.walls import Layer, Wall
from thermibat.thermal import (
    RE2020_THRESHOLDS,
    RT2012_THRESHOLDS,
    ThermalBridge,
    Thresholds,
    deperdition_totale,
    dephasage_attenuation,
    evaluer_paroi,
    hp_total,
    inertie,
    puissance_dissipee,
    resistance_totale,
    transmittance,
)

LAINE = Material(nom="Laine de verre", lambda_=0.04, rho=20, cp=840)
BETON = Material(nom="Béton armé", lambda_=1.4, rho=2400, cp=920)


def test_resistance_totale_matches_manual_calc():
    wall = Wall(nom="Mur simple", layers=[Layer(LAINE, 0.10)], Rsi=0.13, Rse=0.04)
    attendu = 0.10 / 0.04 + 0.13 + 0.04
    assert resistance_totale(wall) == pytest.approx(attendu)


def test_transmittance_is_inverse_of_resistance():
    wall = Wall(nom="Mur simple", layers=[Layer(LAINE, 0.10)])
    assert transmittance(wall) == pytest.approx(1 / resistance_totale(wall))


def test_thermal_bridge_hp():
    bridge = ThermalBridge(nom="Balcon", psi=0.5, length_m=4)
    assert bridge.hp == pytest.approx(2.0)


def test_thermal_bridge_negative_psi_raises():
    with pytest.raises(ValueError):
        ThermalBridge(nom="Balcon", psi=-0.1, length_m=4)


def test_hp_total_sums_bridges():
    bridges = [ThermalBridge("A", 0.1, 10), ThermalBridge("B", 0.2, 5)]
    assert hp_total(bridges) == pytest.approx(0.1 * 10 + 0.2 * 5)


def test_deperdition_totale_combines_paroi_et_ponts():
    wall = Wall(nom="Mur", layers=[Layer(LAINE, 0.10)])
    bridges = [ThermalBridge("A", 0.1, 10)]
    H = deperdition_totale(wall, surface_m2=10, bridges=bridges)
    assert H == pytest.approx(transmittance(wall) * 10 + 1.0)


def test_deperdition_totale_surface_non_positive_raises():
    wall = Wall(nom="Mur", layers=[Layer(LAINE, 0.10)])
    with pytest.raises(ValueError):
        deperdition_totale(wall, surface_m2=0)


def test_puissance_dissipee():
    assert puissance_dissipee(H_total=5.0, delta_T=20.0) == pytest.approx(100.0)


def test_inertie_additive_par_couche():
    wall = Wall(nom="Mur", layers=[Layer(BETON, 0.10), Layer(LAINE, 0.10)])
    attendu = (2400 * 920 * 0.10) + (20 * 840 * 0.10)
    assert inertie(wall) == pytest.approx(attendu)


def test_dephasage_attenuation_within_physical_bounds():
    wall = Wall(nom="Mur lourd", layers=[Layer(BETON, 0.30)])
    dephasage_h, attenuation = dephasage_attenuation(wall)
    assert dephasage_h >= 0
    assert 0 <= attenuation <= 1


def test_dephasage_augmente_avec_epaisseur():
    fin = Wall(nom="Fin", layers=[Layer(BETON, 0.10)])
    epais = Wall(nom="Épais", layers=[Layer(BETON, 0.40)])
    dephasage_fin, _ = dephasage_attenuation(fin)
    dephasage_epais, _ = dephasage_attenuation(epais)
    assert dephasage_epais > dephasage_fin


def test_evaluer_paroi_sur_5_exemples(example_walls):
    assert len(example_walls) == 5
    for wall in example_walls.values():
        resultat = evaluer_paroi(wall)
        assert resultat.R > 0
        assert resultat.U > 0
        assert resultat.masse_kg_m2 > 0
        assert resultat.dephasage_h >= 0
        assert 0 <= resultat.attenuation <= 1


def test_seuils_re2020_plus_stricts_que_rt2012():
    for type_paroi in RE2020_THRESHOLDS:
        assert RE2020_THRESHOLDS[type_paroi].u_max < RT2012_THRESHOLDS[type_paroi].u_max


def test_conforme_u_selon_seuil_parametrable():
    wall = Wall.from_preset("Mur isolé", [Layer(LAINE, 0.20)], "mur")
    resultat = evaluer_paroi(wall)
    seuil_permissif = Thresholds(u_max=10.0)
    seuil_strict = Thresholds(u_max=0.001)
    assert resultat.conforme_u(seuil_permissif) is True
    assert resultat.conforme_u(seuil_strict) is False
