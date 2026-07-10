import pytest

from thermibat.examples import build_example_walls
from thermibat.materials import MaterialLibrary


@pytest.fixture(scope="session")
def material_library() -> MaterialLibrary:
    return MaterialLibrary.from_csv()


@pytest.fixture(scope="session")
def example_walls(material_library):
    return build_example_walls(material_library)
