
import ipaddress
import socket

from urllib.parse import urlsplit


def validate_public_url(url):

    try:
        parsed = urlsplit(url)

        if parsed.scheme not in ("http", "https"):
            raise ValueError("Only HTTP and HTTPS are allowed")

        if not parsed.hostname:
            raise ValueError("Invalid hostname")

        if parsed.username or parsed.password:
            raise ValueError("URL credentials are not allowed")

        if parsed.port not in (None, 80, 443):
            raise ValueError("Only standard web ports are allowed")

        hostname = parsed.hostname.lower().rstrip(".")

        if hostname == "localhost" or hostname.endswith(".localhost"):
            raise ValueError("Local addresses are not allowed")

    except ValueError:
        raise

    try:
        addresses = socket.getaddrinfo(
            hostname,
            parsed.port or (
                443 if parsed.scheme == "https" else 80
            ),
            type=socket.SOCK_STREAM
        )

    except socket.gaierror:
        # Allow nonexistent domains to be monitored.
        # The HTTP checker will report a DNS failure.
        return url

    if not addresses:
        raise ValueError("No addresses found")

    for address in addresses:

        ip = ipaddress.ip_address(address[4][0])

        if not ip.is_global or ip.is_multicast:
            raise ValueError(
                "Private or restricted network addresses "
                "are not allowed"
            )

    return url
