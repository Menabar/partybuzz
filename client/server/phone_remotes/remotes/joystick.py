from ..base import BaseRemote
from ..models import RemoteType
from phone_ui.screens import send_screen

import json


class JoystickRemote(BaseRemote):
    """Dual-joystick + 4-button console controller remote.

    Input messages:
        {"type": "stick", "stick": "left"|"right", "x": float, "y": float}
        {"type": "button", "button": "a"|"b"|"x"|"y", "pressed": bool}

    States control which inputs are active and what info is displayed.
    """

    remote_type = RemoteType.JOYSTICK

    async def handle_input(self, message: dict):
        sc = self.state_config
        msg_type = message.get("type")

        if msg_type == "stick":
            stick = message.get("stick")
            if sc and sc.inputs_enabled and f"stick_{stick}" not in sc.inputs_enabled:
                return
            x = float(message.get("x", 0))
            y = float(message.get("y", 0))
            await self.on_stick(stick, x, y)

        elif msg_type == "button":
            button = message.get("button")
            if sc and sc.inputs_enabled and f"btn_{button}" not in sc.inputs_enabled:
                return
            pressed = message.get("pressed", False)
            await self.on_button(button, pressed)

    async def on_stick(self, stick: str, x: float, y: float):
        """Override: handle joystick movement. stick is 'left' or 'right'."""
        pass

    async def on_button(self, button: str, pressed: bool):
        """Override: handle button press/release. button is 'a','b','x','y'."""
        pass

    async def send_screen(self):
        sc = self.state_config
        display = sc.display if sc else {}
        enabled = sc.inputs_enabled if sc and sc.inputs_enabled else [
            "stick_left", "stick_right", "btn_a", "btn_b", "btn_x", "btn_y",
        ]
        label = (sc.label if sc and sc.label else self.config.label) or ""
        await send_screen(
            self.manager,
            self.client_id,
            self.get_screen_name(),
            {
                "remote_id": self.config.id,
                "label": label,
                "state": self._current_state or "",
                "display_json": json.dumps(display),
                "enabled_json": json.dumps(enabled),
            },
        )

    def get_screen_name(self) -> str:
        return "remotes/joystick"
