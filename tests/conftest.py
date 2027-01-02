import pytest

from detector import load_models


@pytest.fixture(scope="session")
def models():
    """The trained models in models/. Loaded once, because the forest is large."""
    return load_models()
