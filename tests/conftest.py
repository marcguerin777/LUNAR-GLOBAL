"""Configuration pytest globale.

Le sandbox de test n'a PAS d'accès réseau : la résolution DNS réelle
échoue. Avec la politique "DNS fail = bloquer" (revue point 7), les
URLs avec hostname seraient bloquées dans les tests. On mocke
DownloadSecurityManager._resolve_and_check_ip pour simuler une
résolution réussie vers une IP publique. Les tests de sécurité qui
vérifient le blocage DNS patchent eux-mêmes la résolution.

On ne patche PAS socket.getaddrinfo globalement : httpx aurait sinon
tenté de vraies connexions TCP avec des timeouts longs.
"""

from unittest.mock import patch

import pytest

from lunar_global.validation.security import DownloadSecurityManager


@pytest.fixture(autouse=True)
def mock_dns_resolution():
    """Simule une résolution DNS réussie (IP publique) pour les tests."""
    with patch.object(
        DownloadSecurityManager,
        "_resolve_and_check_ip",
        return_value={"valid": True},
    ):
        yield
