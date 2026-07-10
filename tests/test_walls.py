import pytest

from thermibat.materials import Material
from thermibat.walls import Layer, Wall, SURFACE_RESISTANCE_PRESETS

BETON = Material(nom="Béton armé", lambda_=1.4, rho=2400, cp=920)


def test_layer_resistance():
    layer = Layer(BETON, 0.20)
    assert layer.resistance == pytest.approx(0.20 / 1.4)


def test_layer_mass_and_heat_capacity_per_area():
    layer = Layer(BETON, 0.20)
    assert layer.mass_per_area == pytest.approx(2400 * 0.20)
    assert layer.heat_capacity_per_area == pytest.approx(2400 * 920 * 0.20)


@pytest.mark.parametrize("thickness", [0, -0.1])
def test_layer_non_positive_thickness_raises(thickness):
    with pytest.raises(ValueError):
        Layer(BETON, thickness)


def test_layer_implausible_thickness_raises():
    with pytest.raises(ValueError):
        Layer(BETON, 20)  # probablement saisi en cm au lieu de m


def test_wall_requires_at_least_one_layer():
    with pytest.raises(ValueError):
        Wall(nom="Vide", layers=[])


def test_wall_invalid_surface_resistance_raises():
    with pytest.raises(ValueError):
        Wall(nom="Mur", layers=[Layer(BETON, 0.2)], Rsi=0, Rse=0.04)


def test_wall_from_preset_assigns_surface_resistances():
    wall = Wall.from_preset("Toit", [Layer(BETON, 0.15)], "toiture")
    assert wall.Rsi == SURFACE_RESISTANCE_PRESETS["toiture"]["Rsi"]
    assert wall.Rse == SURFACE_RESISTANCE_PRESETS["toiture"]["Rse"]


def test_wall_from_preset_unknown_type_raises():
    with pytest.raises(ValueError):
        Wall.from_preset("Mur", [Layer(BETON, 0.2)], "type_inconnu")


def test_wall_thickness_and_mass_are_additive():
    wall = Wall(nom="Mur", layers=[Layer(BETON, 0.10), Layer(BETON, 0.10)])
    assert wall.thickness_m == pytest.approx(0.20)
    assert wall.mass_per_area == pytest.approx(2 * 2400 * 0.10)
