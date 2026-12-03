
from unittest.mock import patch, MagicMock

import requests

from monitor import check_website
import pytest


@pytest.fixture(autouse=True)
def mock_url_validation():
    with patch("monitor.validate_public_url"):
        yield

@patch("monitor.requests.get")
def test_website_up(mock_get):

    response = MagicMock()
    response.status_code = 200
    mock_get.return_value.__enter__.return_value = response

    result = check_website("https://example.com")

    assert result["status"] == "UP"
    assert result["status_code"] == 200
    mock_get.assert_called_once()
    assert mock_get.call_args.kwargs["allow_redirects"] is False

@patch("monitor.requests.get")
def test_website_down(mock_get):

    response = MagicMock()
    response.status_code = 503
    response.reason = "Service Unavailable"

    mock_get.return_value.__enter__.return_value = response

    result = check_website("https://example.com")

    assert result["status"] == "DOWN"
    assert result["status_code"] == 503


@patch("monitor.requests.get")
def test_timeout(mock_get):

    mock_get.side_effect = requests.exceptions.Timeout

    result = check_website("https://example.com")

    assert result["status"] == "DOWN"
    assert result["error"] == "Request timed out"


@patch("monitor.requests.get")
def test_ssl_error(mock_get):

    mock_get.side_effect = requests.exceptions.SSLError

    result = check_website("https://example.com")

    assert result["status"] == "DOWN"
    assert "SSL" in result["error"]


@patch("monitor.time.perf_counter", side_effect=[0, 3])
@patch("monitor.requests.get")
def test_slow_website(mock_get, mock_time):

    response = MagicMock()
    response.status_code = 200
    mock_get.return_value.__enter__.return_value = response

    result = check_website("https://example.com")

    assert result["status"] == "SLOW"
    assert result["response_time"] == 3000
