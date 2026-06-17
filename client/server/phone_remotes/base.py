from abc import ABC, abstractmethod

from .models import RemoteType, RemoteConfig, StateConfig


class BaseRemote(ABC):
    remote_type: RemoteType

    def __init__(self, config: RemoteConfig, manager, client_id: str):
        self.config = config
        self.manager = manager
        self.client_id = client_id
        self._current_state: str | None = None

    @property
    def current_state(self) -> str | None:
        return self._current_state

    @property
    def state_config(self) -> StateConfig | None:
        if self._current_state and self._current_state in self.config.states:
            return self.config.states[self._current_state]
        return None

    async def set_state(self, state_name: str):
        """Transition to a new state — updates the phone screen accordingly."""
        self._current_state = state_name
        await self.send_screen()

    @abstractmethod
    async def handle_input(self, message: dict):
        """Process an incoming WebSocket message from the phone."""
        ...

    async def send_output(self, data: dict):
        """Send a data update to the phone client."""
        await self.manager.send(self.client_id, {
            "type": "remote_data",
            "remote_id": self.config.id,
            "state": self._current_state,
            **data,
        })

    @abstractmethod
    async def send_screen(self):
        """Send the current screen to the phone."""
        ...

    @abstractmethod
    def get_screen_name(self) -> str:
        """Return the screen template path for this remote type."""
        ...
