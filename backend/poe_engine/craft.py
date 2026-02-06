from abc import ABC, abstractmethod
from typing import override

from .constants import NO_MODIFIER, UNWANTED_MODIFIER
from .item import Item
from .parser import ProcessedModifier


class CraftStrategy(ABC):
    @abstractmethod
    def is_terminal(self, item: Item) -> bool: ...

    @abstractmethod
    def prune(self, item: Item) -> bool: ...

    @abstractmethod
    def make_generic(self, item: Item) -> Item: ...


class ModGroupStrategy(CraftStrategy):
    def __init__(
        self,
        require_groups: list[set[int]],
        base_modifiers: list[ProcessedModifier],
        *,
        allow_extra_mods: bool = True,
        exact_mod: bool = False,
    ) -> None:
        super().__init__()
        self.require_groups: list[set[int]] = require_groups
        self.base_modifiers: list[ProcessedModifier] = base_modifiers
        self.allow_extra_mods: bool = allow_extra_mods
        self.exact_mod: bool = exact_mod

        # Pre-compute valid mod IDs for each requirement group
        self._valid_mod_ids: list[set[int]] = []
        for wanted_group in require_groups:
            valid_ids: set[int] = set()
            for wanted_mod_id in wanted_group:
                # Always include exact match
                valid_ids.add(wanted_mod_id)

                # If not exact_mod, include mods with same name and tier <= wanted tier
                if not self.exact_mod and wanted_mod_id < len(base_modifiers):
                    wanted_mod = base_modifiers[wanted_mod_id]
                    for i, mod in enumerate(base_modifiers):
                        if (
                            mod.modifier_name == wanted_mod.modifier_name
                            and mod.tier >= wanted_mod.tier
                        ):
                            valid_ids.add(i)

            self._valid_mod_ids.append(valid_ids)

        # Pre-compute flattened set of all valid mod IDs (for prune/make_generic)
        self._all_valid_mod_ids: set[int] = {
            mod_id for valid_ids in self._valid_mod_ids for mod_id in valid_ids
        }

    @override
    def is_terminal(self, item: Item) -> bool:
        if not self.require_groups:
            return True

        hits = [False] * len(self._valid_mod_ids)
        extras = 0
        for m in item.get_prefix_modifiers() + item.get_suffix_modifiers():
            if m == NO_MODIFIER:
                continue
            if m == UNWANTED_MODIFIER:
                extras += 1
                continue
            matched = False
            for idx, valid_ids in enumerate(self._valid_mod_ids):
                if m in valid_ids:
                    hits[idx] = True
                    matched = True
                    break
            if not matched:
                extras += 1

        if not self.allow_extra_mods and extras > 0:
            return False
        return all(hits)

    @override
    def prune(self, item: Item) -> bool:
        if self.allow_extra_mods:
            return False
        for m in item.get_prefix_modifiers() + item.get_suffix_modifiers():
            if m == NO_MODIFIER:
                continue
            if m not in self._all_valid_mod_ids:
                return True
        return False

    @override
    def make_generic(self, item: Item) -> Item:
        for i, m in enumerate(item.prefix_modifiers):
            if m != NO_MODIFIER and m not in self._all_valid_mod_ids:
                item.set_prefix_at(i, UNWANTED_MODIFIER)
        for i, m in enumerate(item.suffix_modifiers):
            if m != NO_MODIFIER and m not in self._all_valid_mod_ids:
                item.set_suffix_at(i, UNWANTED_MODIFIER)
        for i, m in enumerate(item.fractured_modifiers):
            if m not in self._all_valid_mod_ids:
                item.set_fractured_modifier_at(i, UNWANTED_MODIFIER)
        return item
