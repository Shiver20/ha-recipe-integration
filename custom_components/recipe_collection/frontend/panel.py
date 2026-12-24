"""Serve the page's files and add it to the sidebar."""

from dataclasses import dataclass
from functools import cache
import hashlib
import json
from pathlib import Path
from typing import TYPE_CHECKING

from homeassistant.components import panel_custom
from homeassistant.components.frontend import async_remove_panel
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import callback

if TYPE_CHECKING:
    from custom_components.recipe_collection.data import RecipeCollectionConfigEntry
    from homeassistant.core import HomeAssistant

PAGE_PATH = "recipe-collection"
WWW = Path(__file__).parent / "www"


@dataclass(frozen=True)
class _Files:
    """What the page's files say about themselves."""

    url: str
    titles: dict[str, str]


@cache
def _read_files() -> _Files:
    """
    Read every file once per start; blocking, so it runs in the executor.

    Returns:
        The URL the files are served from, which changes with their content so that browsers may cache them, and the
        sidebar title for each language.

    """
    digest = hashlib.sha256()
    for path in sorted(WWW.rglob("*")):
        if path.is_file():
            digest.update(path.relative_to(WWW).as_posix().encode())
            digest.update(path.read_bytes())
    titles = {
        path.stem: json.loads(path.read_text(encoding="utf-8"))["sidebar_title"]
        for path in (WWW / "strings").glob("*.json")
    }
    return _Files(url=f"/recipe_collection_static/{digest.hexdigest()[:12]}", titles=titles)


async def async_register_files(hass: HomeAssistant) -> None:
    """Serve the page's files, which Home Assistant cannot stop doing until it restarts."""
    files = await hass.async_add_executor_job(_read_files)
    await hass.http.async_register_static_paths([StaticPathConfig(files.url, str(WWW))])


async def async_register_page(hass: HomeAssistant, entry: RecipeCollectionConfigEntry) -> None:
    """Show the page in the sidebar of every user until the entry unloads."""
    files = await hass.async_add_executor_job(_read_files)
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PAGE_PATH,
        webcomponent_name="recipe-collection-panel",
        sidebar_title=files.titles.get(hass.config.language.partition("-")[0], files.titles["en"]),
        sidebar_icon="mdi:silverware-fork-knife",
        module_url=f"{files.url}/panel.js",
    )

    @callback
    def remove_page() -> None:
        async_remove_panel(hass, PAGE_PATH)

    entry.async_on_unload(remove_page)
