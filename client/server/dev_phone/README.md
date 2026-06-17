# dev_phone — Per-Game Remote Configuration

Each subfolder maps to a game in `dev_games/`. Define which remotes your game uses and how they wire into game logic.

## Adding a remote to your game

1. **Create a subclass** of an existing remote in your game's folder (or use one directly):

```python
# dev_phone/your_game/remote.py
from phone_remotes import JoystickRemote, RemoteConfig, RemoteType, StateConfig

class YourGameController(JoystickRemote):
    def __init__(self, config, manager, client_id, game):
        super().__init__(config, manager, client_id)
        self.game = game

    async def on_stick(self, stick, x, y):
        if stick == "left":
            await self.game.move_player(self.client_id, x, y)

    async def on_button(self, button, pressed):
        if button == "a" and pressed:
            await self.game.player_action(self.client_id)
```

2. **Instantiate with states and register** in your game session:

```python
from phone_remotes import RemoteConfig, RemoteType, StateConfig, register

cfg = RemoteConfig(
    id=f"ctrl-{player.id}",
    remote_type=RemoteType.JOYSTICK,
    label="Controls",
    states={
        "playing": StateConfig(
            display={"banner": "Go!", "led_color": "#44ff44"},
            inputs_enabled=["stick_left", "btn_a", "btn_b"],
        ),
        "waiting": StateConfig(
            display={"banner": "Waiting..."},
            inputs_enabled=[],
        ),
    },
)
remote = YourGameController(cfg, manager, player.id, self.game)
register(remote)
await remote.set_state("waiting")
```

3. **Transition states** during game phases:

```python
# When gameplay starts
for remote in get_by_type(RemoteType.JOYSTICK):
    await remote.set_state("playing")
```

4. **Route incoming messages** from `session.handle_player_message()`:

```python
from phone_remotes import get

async def handle_player_message(self, player_id, msg):
    remote = get(msg.get("remote_id"))
    if remote:
        await remote.handle_input(msg)
```

Available remote types: `JOYSTICK`, `VOTING`, `DRAWING`. See `phone_remotes/REMOTE_TYPES.md` for the full reference.
