"""
API package for recipe_collection.

Exception hierarchy:
    RecipeCollectionApiClientError (base)
    ├── RecipeCollectionApiClientCommunicationError (network/timeout)
    │   └── RecipeCollectionApiClientRateLimitError (429, carries retry_after)
    └── RecipeCollectionApiClientAuthenticationError (401/403)

The coordinator maps them onto ConfigEntryAuthFailed and UpdateFailed; nothing else
in the integration imports this package.
"""

from .client import (
    FAN_SPEEDS,
    RecipeCollectionApiClient,
    RecipeCollectionApiClientAuthenticationError,
    RecipeCollectionApiClientCommunicationError,
    RecipeCollectionApiClientError,
    RecipeCollectionApiClientRateLimitError,
)

__all__ = [
    "FAN_SPEEDS",
    "RecipeCollectionApiClient",
    "RecipeCollectionApiClientAuthenticationError",
    "RecipeCollectionApiClientCommunicationError",
    "RecipeCollectionApiClientError",
    "RecipeCollectionApiClientRateLimitError",
]
