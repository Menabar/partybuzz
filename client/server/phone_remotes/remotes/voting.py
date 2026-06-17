from ..base import BaseRemote
from ..models import RemoteType
from phone_ui.screens import send_screen

import json


class VotingRemote(BaseRemote):
    """Voting controller with state-dependent display and vote targets.

    Input messages:
        {"type": "vote", "target_id": "..."}

    States control what info banner is shown and whether voting is enabled.
    Pass targets via ui_config["targets"] = [{"id": "p1", "name": "Alice"}, ...].
    Each state's display dict can include:
        - "banner": str        (header text shown above targets)
        - "info": str          (secondary info line)
        - "show_targets": bool (whether vote buttons appear)
        - "result": str        (result text, e.g. "Player X was eliminated")
    """

    remote_type = RemoteType.VOTING

    async def handle_input(self, message: dict):
        sc = self.state_config
        if sc and sc.inputs_enabled and "vote" not in sc.inputs_enabled:
            return

        msg_type = message.get("type")
        if msg_type == "vote":
            target_id = message.get("target_id")
            if target_id:
                await self.on_vote(target_id)

    async def on_vote(self, target_id: str):
        """Override: handle a vote cast for target_id."""
        pass

    async def send_screen(self):
        sc = self.state_config
        display = sc.display if sc else {}
        enabled = sc.inputs_enabled if sc and sc.inputs_enabled else ["vote"]
        label = (sc.label if sc and sc.label else self.config.label) or ""
        targets = self.config.ui_config.get("targets", [])
        show_targets = display.get("show_targets", True)

        await send_screen(
            self.manager,
            self.client_id,
            self.get_screen_name(),
            {
                "remote_id": self.config.id,
                "label": label,
                "state": self._current_state or "",
                "banner": display.get("banner", ""),
                "info": display.get("info", ""),
                "result": display.get("result", ""),
                "targets_json": json.dumps(targets),
                "show_targets": "true" if show_targets else "false",
                "voting_enabled": "true" if "vote" in enabled else "false",
                "display_json": json.dumps(display),
            },
        )

    def get_screen_name(self) -> str:
        return "remotes/voting"
