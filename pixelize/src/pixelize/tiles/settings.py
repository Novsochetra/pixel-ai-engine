from dataclasses import dataclass, field

STONE, EARTH = "stone", "earth"
KINDS = {STONE: "Cut stone", EARTH: "Earth or rock"}
# The game's tiles are 16 pixels; the paintings hold four of their own pixels for each of those.
GAME_TILE = 16
TILES = (16, 32)
PAINTED = 64


@dataclass(frozen=True)
class Settings:
    kind: str = EARTH
    tile: int = GAME_TILE
    # With fewer, moss and small lights lose their colour to dots.
    colours: int = 48
    # Rows of the wall painting to leave out at its top, where it shows grass.
    wall_from: int = 0
    wall_grey: float = 0
    wall_light: float = 1
    # How far the wall's middle sinks into its own dark colour: bright stones only at the rim, which break up into
    # the dark, leave no join to see. 0 keeps the wall as painted.
    middle_dark: float = 0.7
    edge_grey: float = 0
    edge_light: float = 1
    # Cut stone: the game pixel of the painted top where the slab of the left and of the right end begins.
    ends: tuple[int, int] | None = None
    # How the test room shades deep ground and back walls; the game names these two in its theme.
    shade: str | None = None
    back: str | None = None
    # A piece taken from the other side, turned round: {"right": "left"}.
    turned: dict[str, str] = field(default_factory=dict)

    @property
    def unit(self) -> int:
        return self.tile // GAME_TILE

    @property
    def shrink(self) -> int:
        return PAINTED // self.tile
