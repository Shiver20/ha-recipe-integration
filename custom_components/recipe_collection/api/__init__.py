"""Fetching recipe pages from the internet, free of Home Assistant."""

from .client import PageError, RecipePageClient

__all__ = ["PageError", "RecipePageClient"]
