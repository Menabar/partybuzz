from enum import Enum
from dataclasses import dataclass, field


class RemoteType(Enum):
    JOYSTICK = "joystick"
    VOTING = "voting"
    DRAWING = "drawing"


@dataclass
class StateConfig:
    """What a remote displays/enables during a particular game state."""
    display: dict = field(default_factory=dict)    # template vars for the screen
    inputs_enabled: list[str] = field(default_factory=list)  # which inputs are active
    label: str = ""                                # override label for this state


@dataclass
class RemoteConfig:
    id: str
    remote_type: RemoteType
    label: str
    states: dict[str, StateConfig] = field(default_factory=dict)  # state_name → config
    ui_config: dict = field(default_factory=dict)
