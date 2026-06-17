from .models import RemoteType
from .base import BaseRemote

_remotes: dict[str, BaseRemote] = {}


def register(remote: BaseRemote):
    """Add a remote to the registry by its config ID."""
    _remotes[remote.config.id] = remote


def get(remote_id: str) -> BaseRemote | None:
    """Look up a remote by ID."""
    return _remotes.get(remote_id)


def get_by_type(remote_type: RemoteType) -> list[BaseRemote]:
    """Return all registered remotes of a given type."""
    return [r for r in _remotes.values() if r.config.remote_type == remote_type]


def unregister(remote_id: str):
    """Remove a remote from the registry."""
    _remotes.pop(remote_id, None)


def clear():
    """Remove all remotes from the registry."""
    _remotes.clear()
