"""Tests for the download client, against a server on this computer."""

from collections.abc import Awaitable, Callable
import ssl
from unittest.mock import patch

from aiohttp import web
from aiohttp.test_utils import TestServer
import pytest

from custom_components.recipe_collection.api import PageError, RecipePageClient, client as client_module

type StartServer = Callable[[web.Application], Awaitable[TestServer]]


@pytest.fixture
def client() -> RecipePageClient:
    """Return a client."""
    return RecipePageClient(ssl.create_default_context(), "Test")


@pytest.fixture
async def server(socket_enabled: None, aiohttp_server: StartServer) -> TestServer:
    """Serve a page, and everything that can go wrong."""

    def redirect(target: str) -> Callable[[web.Request], Awaitable[web.Response]]:
        async def handler(request: web.Request) -> web.Response:
            raise web.HTTPFound(target.format(port=request.url.port))

        return handler

    async def page(request: web.Request) -> web.Response:
        return web.Response(body="Käse".encode("latin-1"), headers={"Content-Type": "text/html; charset=latin-1"})

    async def status(request: web.Request) -> web.Response:
        return web.Response(status=int(request.match_info["status"]))

    app = web.Application()
    app.router.add_get("/page", page)
    app.router.add_get("/status/{status}", status)
    app.router.add_get("/moved", redirect("/page#comments"))
    app.router.add_get("/loop", redirect("/loop"))
    app.router.add_get("/to-address", redirect("http://127.0.0.2:{port}/page"))
    app.router.add_get("/to-name", redirect("http://localhost:{port}/page"))
    app.router.add_get("/to-file", redirect("file:///etc/passwd"))
    return await aiohttp_server(app)


@pytest.mark.parametrize(
    ("address", "public"),
    [
        ("104.18.0.1", True),
        ("2606:4700::1", True),
        ("127.0.0.1", False),
        ("0.0.0.0", False),
        ("10.0.0.1", False),
        ("172.16.0.1", False),
        ("192.168.178.1", False),
        ("169.254.169.254", False),
        ("100.64.0.1", False),
        ("224.0.0.1", False),
        ("::1", False),
        ("fe80::1", False),
        ("fd00::1", False),
        ("::ffff:192.168.178.1", False),
        ("64:ff9b::c0a8:b201", False),
        ("2002:c0a8:b201::1", False),
    ],
)
def test_public_addresses(address: str, public: bool) -> None:
    """Home networks are refused in every notation, also wrapped into IPv6."""
    assert client_module.is_public(address) is public


async def test_internal_addresses_are_never_contacted(client: RecipePageClient, server: TestServer) -> None:
    """Neither an address nor a name that leads to this computer opens a connection."""
    for host in ("127.0.0.1", "localhost", "2130706433", "[::1]", "[::ffff:127.0.0.1]"):
        with pytest.raises(PageError) as caught:
            await client.async_get_page(f"http://{host}:{server.port}/page")
        assert caught.value.reason in {"blocked", "unreachable", "invalid_url"}, host
        if host in {"127.0.0.1", "localhost", "[::1]"}:
            assert caught.value.reason == "blocked", host


async def test_redirects_cannot_lead_inside(client: RecipePageClient, server: TestServer) -> None:
    """A public page may move, but not into the home network, by address or by name."""
    allowed = iter([True, False])
    with patch.object(client_module, "is_public", lambda _: next(allowed)), pytest.raises(PageError) as caught:
        await client.async_get_page(str(server.make_url("/to-address")))
    assert caught.value.reason == "blocked"

    first = True

    def only_the_first(_: str) -> bool:
        nonlocal first
        allowed, first = first, False
        return allowed

    with patch.object(client_module, "is_public", only_the_first), pytest.raises(PageError) as caught:
        await client.async_get_page(str(server.make_url("/to-name")))
    assert caught.value.reason == "blocked"


async def test_downloads_and_failures(client: RecipePageClient, server: TestServer) -> None:
    """Text arrives in the right encoding with the final address, and every failure has a reason."""
    with patch.object(client_module, "is_public", return_value=True):
        assert await client.async_get_page(str(server.make_url("/moved"))) == (str(server.make_url("/page")), "Käse")
        assert await client.async_get_image(str(server.make_url("/page"))) == "Käse".encode("latin-1")

        for path, reason in {
            "/status/403": "refused",
            "/status/429": "refused",
            "/status/404": "not_found",
            "/status/500": "unreachable",
            "/loop": "unreachable",
        }.items():
            with pytest.raises(PageError) as caught:
                await client.async_get_page(str(server.make_url(path)))
            assert caught.value.reason == reason, path

        with pytest.raises(PageError):
            await client.async_get_page(str(server.make_url("/to-file")))
        with patch.object(client_module, "MAX_PAGE_SIZE", 2), pytest.raises(PageError) as caught:
            await client.async_get_page(str(server.make_url("/page")))
        assert caught.value.reason == "too_large"
