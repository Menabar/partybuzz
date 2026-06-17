from ..base import BaseRemote
from ..models import RemoteType
from phone_ui.screens import send_screen

import json


class DrawingRemote(BaseRemote):
    """Drawing/editing pad controller with state-dependent tools.

    Input messages:
        {"type": "stroke", "points": [{"x": float, "y": float}, ...], "color": str, "width": int}
        {"type": "clear"}
        {"type": "submit"}
        {"type": "label", "text": "..."}  (for labeling mode)

    States control which tools are available and what prompt/info is shown.
    Each state's display dict can include:
        - "prompt": str       (instruction text shown above canvas)
        - "info": str         (secondary info)
        - "canvas_bg": str    (background color or image URL)
    Each state's inputs_enabled list can include:
        "draw", "erase", "clear", "submit", "label", "color_picker"
    """

    remote_type = RemoteType.DRAWING

    async def handle_input(self, message: dict):
        sc = self.state_config
        enabled = sc.inputs_enabled if sc and sc.inputs_enabled else [
            "draw", "clear", "submit",
        ]
        msg_type = message.get("type")

        if msg_type == "stroke" and "draw" in enabled:
            points = message.get("points", [])
            color = message.get("color", "#ffcc00")
            width = message.get("width", 3)
            await self.on_stroke(points, color, width)

        elif msg_type == "clear" and "clear" in enabled:
            await self.on_clear()

        elif msg_type == "submit" and "submit" in enabled:
            await self.on_submit()

        elif msg_type == "label" and "label" in enabled:
            text = message.get("text", "")
            await self.on_label(text)

    async def on_stroke(self, points: list, color: str, width: int):
        """Override: handle a drawn stroke."""
        pass

    async def on_clear(self):
        """Override: handle canvas clear."""
        pass

    async def on_submit(self):
        """Override: handle drawing submission."""
        pass

    async def on_label(self, text: str):
        """Override: handle text label input."""
        pass

    async def send_screen(self):
        sc = self.state_config
        display = sc.display if sc else {}
        enabled = sc.inputs_enabled if sc and sc.inputs_enabled else [
            "draw", "clear", "submit",
        ]
        label = (sc.label if sc and sc.label else self.config.label) or ""

        colors = self.config.ui_config.get("colors", [
            "#ffcc00", "#ff6600", "#ff4444", "#44ff44", "#4488ff", "#ffffff",
        ])

        await send_screen(
            self.manager,
            self.client_id,
            self.get_screen_name(),
            {
                "remote_id": self.config.id,
                "label": label,
                "state": self._current_state or "",
                "prompt": display.get("prompt", ""),
                "info": display.get("info", ""),
                "canvas_bg": display.get("canvas_bg", "#1a1a2e"),
                "colors_json": json.dumps(colors),
                "enabled_json": json.dumps(enabled),
                "stroke_width": str(self.config.ui_config.get("stroke_width", 3)),
                "display_json": json.dumps(display),
            },
        )

    def get_screen_name(self) -> str:
        return "remotes/drawing"
