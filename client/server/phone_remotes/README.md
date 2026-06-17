# phone_remotes — Remote Control Framework

Reusable phone remote types with server-side logic and client-side SVG/HTML screens.

See [REMOTE_TYPES.md](REMOTE_TYPES.md) for the full reference of all remote types, their messages, states, and Godot asset specs.

## Architecture

```
phone_remotes/             ← Python: base class, types, registry
  remotes/                 ← Python: concrete remote implementations
  REMOTE_TYPES.md          ← Full reference for all types (messages, states, Godot specs)
phone_ui/screens/remotes/  ← HTML/SVG/JS: screen templates sent to phone
dev_phone/                 ← Per-game: subclasses that wire remotes into game logic
```

## Creating a new remote type

### 1. Add the enum value

In `phone_remotes/models.py`:

```python
class RemoteType(Enum):
    JOYSTICK = "joystick"
    VOTING = "voting"
    DRAWING = "drawing"
    YOUR_TYPE = "your_type"   # ← add here
```

### 2. Define the Python class

Create `phone_remotes/remotes/your_remote.py`:

```python
from ..base import BaseRemote
from ..models import RemoteType
from phone_ui.screens import send_screen
import json

class YourRemote(BaseRemote):
    remote_type = RemoteType.YOUR_TYPE

    async def handle_input(self, message: dict):
        sc = self.state_config
        enabled = sc.inputs_enabled if sc and sc.inputs_enabled else ["default_input"]
        if message.get("type") == "action" and "default_input" in enabled:
            await self.on_action(message.get("value"))

    async def on_action(self, value):
        """Override in game-specific subclass."""
        pass

    async def send_screen(self):
        sc = self.state_config
        display = sc.display if sc else {}
        label = (sc.label if sc and sc.label else self.config.label) or ""
        await send_screen(
            self.manager, self.client_id,
            self.get_screen_name(),
            {"remote_id": self.config.id, "label": label, "display_json": json.dumps(display)},
        )

    def get_screen_name(self) -> str:
        return "remotes/your_remote"
```

### 3. Create the screen template

Create `phone_ui/screens/remotes/your_remote.html`:

- Use SVG for the remote body/frame (gradients, shapes, glow effects)
- Use `{{remote_id}}`, `{{label}}`, `{{display_json}}` template vars
- Call `window.send({type: "action", remote_id: remoteId, ...})` on user input
- Implement `window.onGameData` for real-time state updates
- Add touch event handlers (`touchstart`/`touchend`) for mobile

### 4. Export it

In `phone_remotes/__init__.py`, add the import and `__all__` entry.

### 5. Document it

Add a section to `REMOTE_TYPES.md` with input/output messages, states, and Godot asset spec.

## Existing remotes

| Type | Class | Screen | Hooks |
|------|-------|--------|-------|
| `JOYSTICK` | `JoystickRemote` | `remotes/joystick.html` | `on_stick(stick, x, y)`, `on_button(button, pressed)` |
| `VOTING` | `VotingRemote` | `remotes/voting.html` | `on_vote(target_id)` |
| `DRAWING` | `DrawingRemote` | `remotes/drawing.html` | `on_stroke(points, color, width)`, `on_clear()`, `on_submit()`, `on_label(text)` |
