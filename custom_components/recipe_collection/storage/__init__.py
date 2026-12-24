"""Persistence for recipe_collection."""

from .recipes import RecipeCollectionStorage, RecipeNotFoundError

__all__ = ["RecipeCollectionStorage", "RecipeNotFoundError"]
