from pydantic import BaseModel


class ModifierInfo(BaseModel):
    """A modifier that can appear on an item."""
    index: int
    name: str
    affix: str  # "prefix" or "suffix"
    tier: int
    weight: int
    values: str  # The stat values, e.g., "10-15"
    mtypes: list[str]  # Mod types/tags


class SolveRequest(BaseModel):
    """Request to solve for optimal crafting path."""
    item_base_id: str  # e.g., "20" for the bow
    wanted_mods: list[int]  # indices of desired modifiers
    currency_costs: dict[str, float] | None = None  # optional custom costs
    enabled_currencies: list[str] | None = None  # which currencies to use
    allow_extra_mods: bool = False  # allow unwanted mods on final item
    exact_mod: bool = False  # require exact tier match (not tier or better)


class TransitionInfo(BaseModel):
    """A single transition in the policy."""
    next_state: list[str]  # mod names in the resulting state
    probability: float
    is_terminal: bool = False


class StatePolicy(BaseModel):
    """Policy for a single state."""
    state: list[str]  # mod names in this state
    action: str  # currency to use
    transitions: list[TransitionInfo]


class SolveResponse(BaseModel):
    """Response containing the optimal policy."""
    expected_cost: float
    expected_steps: float
    policy: list[StatePolicy]


class ModListResponse(BaseModel):
    """List of available modifiers for an item base."""
    item_base_id: str
    modifiers: list[ModifierInfo]


class BaseItem(BaseModel):
    """A specific item within a base type."""
    id: str
    name: str
    icon: str | None = None
    level: int | None = None


class BaseType(BaseModel):
    """A base type (e.g., Bows, Amulets) that shares modifiers."""
    id: str
    name: str
    icon: str | None = None
    items: list[BaseItem] = []


class Category(BaseModel):
    """A category grouping related base types."""
    id: str
    name: str
    bases: list[BaseType] = []


class BasesResponse(BaseModel):
    """Response containing all categories and base types."""
    categories: list[Category]
