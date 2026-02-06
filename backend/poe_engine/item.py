from dataclasses import dataclass, field
from typing import override

from .constants import MAX_MODIFIERS, NO_MODIFIER, Rarity


@dataclass
class Item:
    prefix_modifiers: list[int] = field(default_factory=list)
    suffix_modifiers: list[int] = field(default_factory=list)
    _rarity: Rarity = Rarity.NORMAL
    max_prefix_slots: int = MAX_MODIFIERS
    max_suffix_slots: int = MAX_MODIFIERS
    fractured_modifiers: list[int] = field(default_factory=list)
    imprint_state: "Item | None" = field(default=None, repr=False, compare=False)
    _cached_state_key: tuple | None = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if not self.prefix_modifiers:
            self.prefix_modifiers = [NO_MODIFIER] * self.max_prefix_slots
        elif len(self.prefix_modifiers) != self.max_prefix_slots:
            raise ValueError("prefix_modifiers length must match max_prefix_slots")

        if not self.suffix_modifiers:
            self.suffix_modifiers = [NO_MODIFIER] * self.max_suffix_slots
        elif len(self.suffix_modifiers) != self.max_suffix_slots:
            raise ValueError("suffix_modifiers length must match max_suffix_slots")

    def _invalidate_cache(self) -> None:
        self._cached_state_key = None

    @override
    def __hash__(self) -> int:
        return hash(self._state_key())

    @override
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Item):
            return False
        return self._state_key() == other._state_key()

    def add_prefix(self, idx: int) -> None:
        for i in range(self.max_prefix_slots):
            if self.prefix_modifiers[i] == NO_MODIFIER:
                self.prefix_modifiers[i] = idx
                self._invalidate_cache()
                return
        raise RuntimeError("Prefix modifiers are full")

    def set_prefix_at(self, index: int, value: int) -> None:
        self.prefix_modifiers[index] = value
        self._invalidate_cache()

    def add_suffix(self, idx: int) -> None:
        for i in range(self.max_suffix_slots):
            if self.suffix_modifiers[i] == NO_MODIFIER:
                self.suffix_modifiers[i] = idx
                self._invalidate_cache()
                return
        raise RuntimeError("Suffix modifiers are full")

    def remove_prefix(self, mod_value: int) -> None:
        if mod_value not in self.prefix_modifiers:
            raise ValueError("Modifier not found in prefix modifiers")
        if mod_value in self.fractured_modifiers:
            raise ValueError("Cannot remove a fractured modifier")
        self.prefix_modifiers.remove(mod_value)
        self.prefix_modifiers.append(NO_MODIFIER)
        self._invalidate_cache()

    def remove_suffix(self, mod_value: int) -> None:
        if mod_value not in self.suffix_modifiers:
            raise ValueError("Modifier not found in suffix modifiers")
        if mod_value in self.fractured_modifiers:
            raise ValueError("Cannot remove a fractured modifier")
        self.suffix_modifiers.remove(mod_value)
        self.suffix_modifiers.append(NO_MODIFIER)
        self._invalidate_cache()

    def set_suffix_at(self, index: int, value: int) -> None:
        self.suffix_modifiers[index] = value
        self._invalidate_cache()

    def update_rarity(self, rarity: Rarity) -> None:
        self._rarity = rarity
        self._invalidate_cache()

    def get_prefix_modifiers(self) -> list[int]:
        return [m for m in self.prefix_modifiers if m != NO_MODIFIER]

    def get_suffix_modifiers(self) -> list[int]:
        return [m for m in self.suffix_modifiers if m != NO_MODIFIER]

    def rarity(self) -> Rarity:
        return self._rarity

    def clone(self) -> "Item":
        new_item = Item(
            prefix_modifiers=self.prefix_modifiers.copy(),
            suffix_modifiers=self.suffix_modifiers.copy(),
            _rarity=self._rarity,
            max_prefix_slots=self.max_prefix_slots,
            max_suffix_slots=self.max_suffix_slots,
            fractured_modifiers=self.fractured_modifiers.copy(),
        )
        new_item.imprint_state = self.imprint_state
        new_item._cached_state_key = self._cached_state_key
        return new_item

    def set_fractured_modifiers(self, mods: list[int]) -> None:
        self.fractured_modifiers = mods
        self._invalidate_cache()

    def add_fractured_modifier(self, idx: int) -> None:
        self.fractured_modifiers.append(idx)
        self._invalidate_cache()

    def set_fractured_modifier_at(self, index: int, value: int) -> None:
        self.fractured_modifiers[index] = value
        self._invalidate_cache()


    def imprint(self, other: "Item") -> None:
        self.imprint_state = other.clone()
        self._invalidate_cache()

    def clear_imprint(self) -> None:
        self.imprint_state = None
        self._invalidate_cache()

    def has_imprint(self) -> bool:
        return self.imprint_state is not None

    def _state_key(
        self,
    ) -> tuple:
        if self._cached_state_key is not None:
            return self._cached_state_key
        prefixes = tuple(sorted(m for m in self.prefix_modifiers if m != NO_MODIFIER))
        suffixes = tuple(sorted(m for m in self.suffix_modifiers if m != NO_MODIFIER))
        fractured = tuple(sorted(self.fractured_modifiers))
        if self.imprint_state:
            imp = self.imprint_state
            imp_prefixes = tuple(
                sorted(m for m in imp.prefix_modifiers if m != NO_MODIFIER)
            )
            imp_suffixes = tuple(
                sorted(m for m in imp.suffix_modifiers if m != NO_MODIFIER)
            )
            imprint_key: tuple[tuple[int, ...], tuple[int, ...], Rarity] | None = (
                imp_prefixes,
                imp_suffixes,
                imp._rarity,
            )
        else:
            imprint_key = None
        self._cached_state_key = (
            prefixes,
            suffixes,
            self._rarity,
            fractured,
            imprint_key,
        )
        return self._cached_state_key
