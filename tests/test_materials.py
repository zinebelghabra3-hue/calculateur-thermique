import math

import pytest

from thermibat.materials import Material, MaterialLibrary


def test_material_properties():
    mat = Material(nom="Test", lambda_=0.04, rho=20, cp=840)
    assert mat.diffusivite == pytest.approx(0.04 / (20 * 840))
    assert mat.effusivite == pytest.approx(math.sqrt(0.04 * 20 * 840))
    assert mat.capacite_volumique == pytest.approx(20 * 840)


@pytest.mark.parametrize("field,value", [("lambda_", 0), ("rho", -1), ("cp", 0)])
def test_material_invalid_property_raises(field, value):
    kwargs = {"nom": "Test", "lambda_": 0.04, "rho": 20, "cp": 840}
    kwargs[field] = value
    with pytest.raises(ValueError):
        Material(**kwargs)


def test_library_from_csv_contains_expected_materials(material_library):
    assert "Béton armé" in material_library
    assert "Laine de verre" in material_library
    assert len(material_library) >= 20


def test_library_get_returns_material(material_library):
    mat = material_library.get("Béton armé")
    assert mat.nom == "Béton armé"
    assert mat.lambda_ == pytest.approx(1.4)


def test_library_get_unknown_raises_keyerror(material_library):
    with pytest.raises(KeyError):
        material_library.get("Matériau inexistant")


def test_library_add_and_names():
    lib = MaterialLibrary()
    lib.add(Material(nom="Custom", lambda_=0.05, rho=100, cp=1000))
    assert lib.names() == ["Custom"]
    assert len(lib) == 1
