"""Persistence for recipe_collection."""

from .images import ImageError, shrink
from .recipes import RecipeCollectionStorage, RecipeNotFoundError, RecipeNotSavedError

__all__ = ["ImageError", "RecipeCollectionStorage", "RecipeNotFoundError", "RecipeNotSavedError", "shrink"]
