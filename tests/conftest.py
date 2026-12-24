import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from pipeline import calculer  # noqa: E402


@pytest.fixture(scope="session")
def resultats():
    """Toute la chaîne, lancée une seule fois sur les extractions du dépôt."""
    return calculer()
