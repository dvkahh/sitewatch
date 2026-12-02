
import pytest

from security import validate_public_url


@pytest.mark.parametrize("url", [
    "http://localhost",
    "http://127.0.0.1",
    "http://192.168.1.1",
    "http://10.0.0.1",
    "http://169.254.169.254",
    "http://[::1]",
    "http://0.0.0.0",
    "file:///example.txt",
    "ftp://example.com",
    "http://example.com:8080"
])
def test_restricted_urls(url):

    with pytest.raises(ValueError):
        validate_public_url(url)
