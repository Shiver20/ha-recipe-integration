"""
Download a page or a picture from an address a user typed in.

The address is untrusted: it must not make Home Assistant talk to the router, a camera, or itself. The check sits
where a connection is opened, so that it sees the address actually used, for every redirect and whatever a name
resolves to at that moment.
"""

import asyncio
from http import HTTPStatus
from ipaddress import IPv4Address, IPv6Address, ip_address, ip_network
import socket
from typing import TYPE_CHECKING, Any, Literal

import aiohttp

if TYPE_CHECKING:
    import ssl

type Reason = Literal["blocked", "invalid_url", "not_found", "refused", "too_large", "unreachable"]

MAX_PAGE_SIZE = 5_000_000
MAX_IMAGE_SIZE = 15_000_000
MAX_REDIRECTS = 5
TIMEOUT = aiohttp.ClientTimeout(total=20)

NAT64 = ip_network("64:ff9b::/96")


class PageError(Exception):
    """An address could not be downloaded, for the given reason."""

    def __init__(self, reason: Reason) -> None:
        """Keep the reason."""
        super().__init__(reason)
        self.reason: Reason = reason


def is_public(address: str) -> bool:
    """
    Tell whether an IP address belongs to the internet, and not to a home network or this computer.

    Returns:
        False also for an IPv6 address that only wraps a private IPv4 address.

    """
    ip = ip_address(address)
    addresses: list[IPv4Address | IPv6Address] = [ip]
    if isinstance(ip, IPv6Address):
        wrapped = [ip.ipv4_mapped, ip.sixtofour]
        if ip in NAT64:
            wrapped.append(IPv4Address(int(ip) & 0xFFFFFFFF))
        addresses += [address for address in wrapped if address]
    return all(address.is_global and not address.is_multicast for address in addresses)


class RecipePageClient:
    """Download from public addresses only, within limits for time, size and redirects."""

    def __init__(self, ssl_context: ssl.SSLContext, user_agent: str) -> None:
        """Remember how to connect; every download uses its own connection."""
        self._ssl_context = ssl_context
        self._headers = {"User-Agent": user_agent}

    async def async_get_page(self, url: str) -> tuple[str, str]:
        """
        Download a page.

        Returns:
            The address after redirects, and the text.

        Raises:
            PageError: If that is not possible or not allowed.

        """
        final_url, data, charset = await self._async_get(url, MAX_PAGE_SIZE)
        try:
            return final_url, data.decode(charset or "utf-8", errors="replace")
        except LookupError:
            return final_url, data.decode("utf-8", errors="replace")

    async def async_get_image(self, url: str) -> bytes:
        """
        Download a picture, without checking that it is one.

        Returns:
            The file.

        Raises:
            PageError: If that is not possible or not allowed.

        """
        return (await self._async_get(url, MAX_IMAGE_SIZE))[1]

    async def _async_get(self, url: str, max_size: int) -> tuple[str, bytes, str | None]:
        blocked = False

        def open_socket(address: tuple[Any, ...]) -> socket.socket:
            nonlocal blocked
            family, kind, protocol, _, target = address
            if not is_public(target[0]):
                blocked = True
                msg = "Address is not public"
                raise OSError(msg)
            return socket.socket(family=family, type=kind, proto=protocol)

        connector = aiohttp.TCPConnector(ssl=self._ssl_context, socket_factory=open_socket)
        try:
            async with (
                aiohttp.ClientSession(connector=connector, headers=self._headers, timeout=TIMEOUT) as session,
                session.get(url, max_redirects=MAX_REDIRECTS) as response,
            ):
                _check_status(response.status)
                data = bytearray()
                async for chunk in response.content.iter_chunked(65536):
                    data += chunk
                    if len(data) > max_size:
                        raise PageError("too_large")
                return str(response.url.with_fragment(None)), bytes(data), response.charset
        except aiohttp.InvalidURL as err:
            raise PageError("invalid_url") from err
        except (aiohttp.ClientError, TimeoutError, asyncio.IncompleteReadError, OSError, ValueError) as err:
            raise PageError("blocked" if blocked else "unreachable") from err


def _check_status(status: int) -> None:
    if status in {HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN, HTTPStatus.TOO_MANY_REQUESTS}:
        raise PageError("refused")
    if status in {HTTPStatus.NOT_FOUND, HTTPStatus.GONE}:
        raise PageError("not_found")
    if status != HTTPStatus.OK:
        raise PageError("unreachable")
