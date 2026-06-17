# Remote Types

Reference for all remote types defined in `models.py`. Each remote has an SVG implementation (HTML screen) and a Godot asset specification.

---

## JOYSTICK

Dual-joystick + 4-button console-style controller.

**Enum:** `RemoteType.JOYSTICK`
**Class:** `JoystickRemote`
**SVG screen:** `phone_ui/screens/remotes/joystick.html`

### Input messages (phone → server)

| type | fields | description |
|------|--------|-------------|
| `stick` | `stick`: `"left"\|"right"`, `x`: float(-1..1), `y`: float(-1..1) | Joystick position. Sent on move and on release (0,0). |
| `button` | `button`: `"a"\|"b"\|"x"\|"y"`, `pressed`: bool | Face button press/release. |

### Output messages (server → phone)

Sent via `send_output()` / `window.onGameData`:

| field | type | description |
|-------|------|-------------|
| `banner` | str | Update the top info text |
| `led_color` | str | Update center LED color (hex) |

### States

`inputs_enabled` values: `stick_left`, `stick_right`, `btn_a`, `btn_b`, `btn_x`, `btn_y`

`display` keys: `banner` (str), `led_color` (str)

### Godot Asset Specification

The Godot project must provide a scene that:

**Scene tree:**
```
JoystickRemote (Control)
├── LeftStick (TouchScreenButton / custom VirtualJoystick)
│   └── outputs: signal stick_moved(x: float, y: float)
├── RightStick (TouchScreenButton / custom VirtualJoystick)
│   └── outputs: signal stick_moved(x: float, y: float)
├── ButtonA (TouchScreenButton)
├── ButtonB (TouchScreenButton)
├── ButtonX (TouchScreenButton)
├── ButtonY (TouchScreenButton)
├── InfoBanner (Label)
└── StatusLED (ColorRect / Sprite2D)
```

**Required signals (output to server via WebSocket):**
- `stick_input(stick: String, x: float, y: float)` — emitted on joystick move, normalized -1..1
- `button_input(button: String, pressed: bool)` — emitted on face button press/release

**Required methods (input from server):**
- `set_state(state_name: String, display: Dictionary, enabled: Array)` — update visual state
- `update_data(data: Dictionary)` — handle real-time data (banner text, LED color)
- `set_inputs_enabled(enabled: Array[String])` — enable/disable individual controls

**Rendering requirements:**
- Viewport: 1080x1920 portrait (phone)
- Joysticks: circular touch zones with movable thumb, spring-back to center on release
- Face buttons: diamond layout (ABXY), visual feedback on press (scale + color change)
- Disable animation: reduce opacity to 0.3 for disabled inputs
- Theme: dark gradient background (#1a1a2e → #22223a), gold accents (#ffcc00)

**WebSocket integration:**
- Connect to `ws://{host}:8001/phone/ws`
- Send JSON: `{"type": "stick", "remote_id": "...", "stick": "left", "x": 0.5, "y": -0.3}`
- Send JSON: `{"type": "button", "remote_id": "...", "button": "a", "pressed": true}`
- Receive JSON: `{"type": "remote_data", "remote_id": "...", "banner": "...", "led_color": "#44ff44"}`

---

## VOTING

State-dependent voting controller with info display and target selection.

**Enum:** `RemoteType.VOTING`
**Class:** `VotingRemote`
**SVG screen:** `phone_ui/screens/remotes/voting.html`

### Input messages (phone → server)

| type | fields | description |
|------|--------|-------------|
| `vote` | `target_id`: str | Cast a vote for a target player. |

### Output messages (server → phone)

| field | type | description |
|-------|------|-------------|
| `banner` | str | Update header banner text |
| `info` | str | Update secondary info line |
| `result` | str | Show result text (e.g. elimination) |
| `led_color` | str | Update frame indicator LEDs |

### States

`inputs_enabled` values: `vote`

`display` keys: `banner` (str), `info` (str), `show_targets` (bool), `result` (str)

Typical state flow:
```
"waiting"  → display: {banner: "Waiting for round...", show_targets: false}, inputs_enabled: []
"voting"   → display: {banner: "Vote to eliminate", show_targets: true}, inputs_enabled: ["vote"]
"voted"    → display: {banner: "Vote cast!", show_targets: false}, inputs_enabled: []
"result"   → display: {banner: "Round result", result: "Alice was eliminated", show_targets: false}, inputs_enabled: []
```

### Godot Asset Specification

**Scene tree:**
```
VotingRemote (Control)
├── FrameHeader (Panel / NinePatchRect)
│   ├── LEDLeft (ColorRect)
│   ├── LEDRight (ColorRect)
│   └── LabelText (Label)
├── Banner (Label)
├── InfoLine (Label)
├── ResultDisplay (PanelContainer)
│   └── ResultLabel (Label)
├── TargetList (VBoxContainer)
│   └── [VoteButton] (Button, dynamically instantiated)
└── VotedConfirmation (Label)
```

**Required signals (output to server):**
- `vote_cast(target_id: String)` — emitted when player taps a target

**Required methods (input from server):**
- `set_state(state_name: String, display: Dictionary, enabled: Array)` — full state transition
- `set_targets(targets: Array[Dictionary])` — populate vote buttons, each `{id, name}`
- `update_data(data: Dictionary)` — update banner, info, result, LED colors
- `set_voting_enabled(enabled: bool)` — toggle vote button interactivity

**Rendering requirements:**
- Viewport: 1080x1920 portrait
- Vote buttons: full-width rounded rectangles, gold gradient on press/selected
- Result display: bordered panel with red accent for elimination results
- Voted state: hide targets, show "Vote cast" confirmation
- Disable animation: buttons fade to 0.4 opacity when voting disabled
- Theme: matches joystick (dark gradient, gold accents)

**WebSocket integration:**
- Send JSON: `{"type": "vote", "remote_id": "...", "target_id": "p2"}`
- Receive JSON: `{"type": "remote_data", "remote_id": "...", "banner": "...", "result": "..."}`

---

## DRAWING

Drawing/editing pad with color picker, stroke tools, and optional labeling.

**Enum:** `RemoteType.DRAWING`
**Class:** `DrawingRemote`
**SVG screen:** `phone_ui/screens/remotes/drawing.html`

### Input messages (phone → server)

| type | fields | description |
|------|--------|-------------|
| `stroke` | `points`: [{x,y}...], `color`: str, `width`: int | A completed stroke path. |
| `clear` | — | Player cleared the canvas. |
| `submit` | — | Player submitted their drawing. |
| `label` | `text`: str | Player submitted a text label. |

### Output messages (server → phone)

| field | type | description |
|-------|------|-------------|
| `prompt` | str | Update the instruction/prompt text |
| `info` | str | Update secondary info line |

### States

`inputs_enabled` values: `draw`, `erase`, `clear`, `submit`, `label`, `color_picker`

`display` keys: `prompt` (str), `info` (str), `canvas_bg` (str — color or CSS value)

Typical state flow:
```
"drawing"    → display: {prompt: "Draw a cat"}, inputs_enabled: ["draw", "clear", "color_picker"]
"labeling"   → display: {prompt: "Label your drawing"}, inputs_enabled: ["label", "submit"]
"reviewing"  → display: {prompt: "Waiting for others..."}, inputs_enabled: []
"guessing"   → display: {prompt: "What is this?"}, inputs_enabled: ["label", "submit"]
```

### Godot Asset Specification

**Scene tree:**
```
DrawingRemote (Control)
├── PromptLabel (Label)
├── InfoLabel (Label)
├── TabletFrame (Panel / NinePatchRect)
│   ├── CanvasBG (ColorRect)
│   └── DrawingSurface (Control / custom node)
│       └── handles touch input → Line2D children per stroke
├── ToolBar (HBoxContainer)
│   ├── ColorPalette (HBoxContainer)
│   │   └── [ColorDot] (Button, per color)
│   ├── Separator (VSeparator)
│   ├── ClearButton (Button)
│   └── SubmitButton (Button)
└── LabelRow (HBoxContainer)
    ├── LabelInput (LineEdit)
    └── LabelButton (Button)
```

**Required signals (output to server):**
- `stroke_drawn(points: Array[Vector2], color: String, width: int)` — emitted on touch release
- `canvas_cleared()` — emitted on clear button press
- `drawing_submitted()` — emitted on send button press
- `label_submitted(text: String)` — emitted on label button press

**Required methods (input from server):**
- `set_state(state_name: String, display: Dictionary, enabled: Array)` — full state transition
- `update_data(data: Dictionary)` — update prompt, info text
- `set_inputs_enabled(enabled: Array[String])` — show/hide tools
- `clear_canvas()` — programmatically clear all strokes
- `set_colors(colors: Array[String])` — set available palette colors

**Rendering requirements:**
- Viewport: 1080x1920 portrait
- Canvas: square aspect ratio within tablet frame, clipped drawing area
- Strokes: Line2D with round caps/joins, variable width and color
- Tablet frame: rounded rectangle with corner accent dots (gold, 0.4 opacity)
- Color dots: 28px circles, white border + glow on selected
- Tool buttons: dark gradient default, gold gradient for primary (Send)
- Label input: dark background, 2px border, appears only when "label" is in enabled inputs
- Theme: dark gradient, gold accents, consistent with other remotes

**WebSocket integration:**
- Send JSON: `{"type": "stroke", "remote_id": "...", "points": [{"x":1.2,"y":3.4}], "color": "#ffcc00", "width": 3}`
- Send JSON: `{"type": "clear", "remote_id": "..."}`
- Send JSON: `{"type": "submit", "remote_id": "..."}`
- Send JSON: `{"type": "label", "remote_id": "...", "text": "a cat"}`
- Receive JSON: `{"type": "remote_data", "remote_id": "...", "prompt": "Draw a house"}`

---

## Common Patterns

### State management

All remotes accept a `states` dict in `RemoteConfig`:

```python
from phone_remotes import RemoteConfig, RemoteType, StateConfig

config = RemoteConfig(
    id="vote-p1",
    remote_type=RemoteType.VOTING,
    label="Elimination Vote",
    states={
        "waiting": StateConfig(
            display={"banner": "Waiting...", "show_targets": False},
            inputs_enabled=[],
            label="Stand by",
        ),
        "voting": StateConfig(
            display={"banner": "Vote now!", "show_targets": True},
            inputs_enabled=["vote"],
        ),
    },
    ui_config={"targets": [{"id": "p2", "name": "Alice"}]},
)
```

Transition states with `await remote.set_state("voting")`.

### Godot ↔ SVG parity

Both implementations must:
1. Accept the same WebSocket JSON messages (same `type` and field names)
2. Emit the same output messages to the server
3. Respond to `set_state()` with the same visual behavior
4. Respect `inputs_enabled` to show/hide/disable controls
5. Use the same coordinate system for drawing (0-320 range in SVG viewBox / Godot viewport)
