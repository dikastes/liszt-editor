from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Callable

from django.db import models


@dataclass(frozen=True)
class ReverseLink:
    """A link from a dmad entity to a related list in another app."""

    label: str
    url: str
    count: int | None = None
    order: int = 100
    show_empty: bool = False


Provider = Callable[[models.Model], ReverseLink | None]

# model class -> key -> (order, provider)
_registry: dict[type[models.Model], dict[str, tuple[int, Provider]]] = {}


def register(
    model: type[models.Model],
    key: str,
    provider: Provider,
    order: int = 100,
) -> None:
    """Register ``provider`` for ``model``.

    Registration is idempotent: registering the same ``key`` for the same
    model replaces the previous provider. This keeps ``AppConfig.ready()``
    safe during autoreload and in tests.
    """

    _registry.setdefault(model, {})[key] = (order, provider)


def unregister(model: type[models.Model], key: str) -> None:
    entries = _registry.get(model)
    if not entries:
        return
    entries.pop(key, None)
    if not entries:
        _registry.pop(model, None)


def reset() -> None:
    """Remove all registrations. Intended for tests."""

    _registry.clear()


def get_links(instance: models.Model) -> list[ReverseLink]:
    """Evaluate and return the registered reverse links for ``instance``.

    Providers are evaluated lazily on access, so no database queries happen
    while the app is starting. Links without any related objects are hidden
    unless they explicitly set ``show_empty``.
    """

    links: list[tuple[int, ReverseLink]] = []

    for order, provider in _registry.get(type(instance), {}).values():
        link = provider(instance)
        if link is None:
            continue
        if link.count == 0 and not link.show_empty:
            continue
        links.append((order, link))

    links.sort(key=lambda entry: (entry[0], entry[1].order, str(entry[1].label)))

    return [link for _, link in links]
