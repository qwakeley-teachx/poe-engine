from abc import ABC, abstractmethod
from itertools import combinations
from typing import override

from .constants import MAX_ITEM_MODIFIERS, MetaMod, Rarity
from .item import Item
from .parser import ProcessedModifier


class Currency(ABC):
    @abstractmethod
    def get_name(self) -> str:
        pass

    @abstractmethod
    def get_cost(self) -> float:
        pass

    @abstractmethod
    def apply(
        self,
        base_modifiers: list[ProcessedModifier],
        wanted_modifiers: list[int],
        item: Item,
    ) -> dict[Item, float] | None:
        pass


class Transmutation(Currency):
    def __init__(self, cost: float) -> None:
        super().__init__()
        self._cost: float = cost

    @override
    def get_name(self) -> str:
        return "transmutation"

    @override
    def get_cost(self) -> float:
        return self._cost

    @override
    def apply(
        self,
        base_modifiers: list[ProcessedModifier],
        wanted_modifiers: list[int],
        item: Item,
    ) -> dict[Item, float] | None:
        prefix_mods = item.get_prefix_modifiers()
        suffix_mods = item.get_suffix_modifiers()
        prefix_weight = get_prefix_weight(base_modifiers, prefix_mods)
        suffix_weight = get_suffix_weight(base_modifiers, suffix_mods)

        if item.rarity() != Rarity.NORMAL or prefix_mods or suffix_mods:
            return None

        probabilities: dict[Item, float] = {}

        # Add single prefix -> 25% chance
        for idx, modifier in enumerate(base_modifiers):
            if modifier.affix != "prefix":
                continue
            new_item = item.clone()
            new_item.add_prefix(idx)
            new_item.update_rarity(Rarity.MAGIC)
            prob = 0.25 * (modifier.weight / prefix_weight)
            probabilities[new_item] = probabilities.get(new_item, 0.0) + prob

        # Add single suffix -> 25% chance
        for idx, modifier in enumerate(base_modifiers):
            if modifier.affix != "suffix":
                continue
            new_item = item.clone()
            new_item.add_suffix(idx)
            new_item.update_rarity(Rarity.MAGIC)
            prob = 0.25 * (modifier.weight / suffix_weight)
            probabilities[new_item] = probabilities.get(new_item, 0.0) + prob

        # Add prefix + suffix combo -> 50% chance
        for p_idx, prefix in enumerate(base_modifiers):
            for s_idx, suffix in enumerate(base_modifiers):
                if prefix.affix != "prefix" or suffix.affix != "suffix":
                    continue
                new_item = item.clone()
                new_item.update_rarity(Rarity.MAGIC)
                new_item.add_prefix(p_idx)
                new_item.add_suffix(s_idx)
                prob = (
                    0.5
                    * (prefix.weight / prefix_weight)
                    * (suffix.weight / suffix_weight)
                )
                probabilities[new_item] = probabilities.get(new_item, 0.0) + prob

        return probabilities if probabilities else None


class Augmentation(Currency):
    def __init__(self, cost: float) -> None:
        super().__init__()
        self._cost: float = cost

    @override
    def get_name(self) -> str:
        return "augmentation"

    @override
    def get_cost(self) -> float:
        return self._cost

    @override
    def apply(
        self,
        base_modifiers: list[ProcessedModifier],
        wanted_modifiers: list[int],
        item: Item,
    ) -> dict[Item, float] | None:
        if item.rarity() != Rarity.MAGIC:
            return None

        prefix_mods = item.get_prefix_modifiers()
        suffix_mods = item.get_suffix_modifiers()
        prefix_weight = get_prefix_weight(base_modifiers, prefix_mods)
        suffix_weight = get_suffix_weight(base_modifiers, suffix_mods)
        current_modifier_names = get_modifier_names(
            base_modifiers, prefix_mods
        ) | get_modifier_names(base_modifiers, suffix_mods)

        pre_len = len(prefix_mods)
        suf_len = len(suffix_mods)

        if pre_len == 0 and suf_len == 0:
            pre_odds, suf_odds = 0.5, 0.5
        elif pre_len == 1 and suf_len == 0:
            pre_odds, suf_odds = 0.0, 1.0
        elif pre_len == 0 and suf_len == 1:
            pre_odds, suf_odds = 1.0, 0.0
        elif pre_len == 1 and suf_len == 1:
            pre_odds, suf_odds = 0.0, 0.0
        else:
            raise RuntimeError("More than 1 modifier on prefix or suffix")

        if pre_odds == 0.0 and suf_odds == 0.0:
            return None

        probabilities: dict[Item, float] = {}
        for idx, modifier in enumerate(base_modifiers):
            odds = pre_odds if modifier.affix == "prefix" else suf_odds

            if modifier.modifier_name in current_modifier_names or odds == 0.0:
                continue

            new_item = item.clone()
            if modifier.affix == "prefix":
                odds = (modifier.weight / prefix_weight) * odds
                new_item.add_prefix(idx)
                probabilities[new_item] = probabilities.get(new_item, 0.0) + odds
            else:
                odds = (modifier.weight / suffix_weight) * odds
                new_item.add_suffix(idx)
                probabilities[new_item] = probabilities.get(new_item, 0.0) + odds

        return probabilities if probabilities else None


class Scour(Currency):
    def __init__(self, cost: float) -> None:
        super().__init__()
        self._cost: float = cost

    @override
    def get_name(self) -> str:
        return "scour"

    @override
    def get_cost(self) -> float:
        return self._cost

    @override
    def apply(
        self,
        base_modifiers: list[ProcessedModifier],
        wanted_modifiers: list[int],
        item: Item,
    ) -> dict[Item, float] | None:
        if item.rarity() == Rarity.NORMAL:
            return None

        if (
            MetaMod.PREFIXES_CANNOT_BE_CHANGED in item.suffix_modifiers
            or MetaMod.SUFFIXES_CANNOT_BE_CHANGED in item.prefix_modifiers
        ):
            return self._handle_meta_mods(item)

        fractured_mods = item.fractured_modifiers.copy()
        new_item = Item()
        new_item.set_fractured_modifiers(fractured_mods)

        for mod_idx in fractured_mods:
            if mod_idx in item.prefix_modifiers:
                new_item.add_prefix(mod_idx)
            elif mod_idx in item.suffix_modifiers:
                new_item.add_suffix(mod_idx)

        if len(fractured_mods) > 2:
            new_item.update_rarity(Rarity.RARE)
        elif len(fractured_mods) >= 1:
            new_item.update_rarity(Rarity.MAGIC)
        return {new_item: 1.0}

    def _handle_meta_mods(self, item: Item) -> dict[Item, float]:
        new_item = item.clone()
        if MetaMod.PREFIXES_CANNOT_BE_CHANGED in new_item.suffix_modifiers:
            for mod_idx in list(new_item.get_suffix_modifiers()):
                if mod_idx in new_item.fractured_modifiers:
                    continue
                if mod_idx == MetaMod.PREFIXES_CANNOT_BE_CHANGED:
                    continue
                new_item.remove_suffix(mod_idx)
            if len(new_item.get_suffix_modifiers()) == 1:
                new_item.update_rarity(Rarity.MAGIC)
            elif len(new_item.get_suffix_modifiers()) == 0:
                new_item.update_rarity(Rarity.NORMAL)
            return {new_item: 1.0}
        if MetaMod.SUFFIXES_CANNOT_BE_CHANGED in new_item.prefix_modifiers:
            for mod_idx in list(new_item.get_prefix_modifiers()):
                if mod_idx in new_item.fractured_modifiers:
                    continue
                if mod_idx == MetaMod.SUFFIXES_CANNOT_BE_CHANGED:
                    continue
                new_item.remove_prefix(mod_idx)
            if len(new_item.get_prefix_modifiers()) == 1:
                new_item.update_rarity(Rarity.MAGIC)
            elif len(new_item.get_prefix_modifiers()) == 0:
                new_item.update_rarity(Rarity.NORMAL)
            return {new_item: 1.0}
        raise RuntimeError("Unrecognized crafted modifier preventing scour.")


class Regal(Currency):
    def __init__(self, cost: float) -> None:
        super().__init__()
        self._cost: float = cost

    @override
    def get_name(self) -> str:
        return "regal"

    @override
    def get_cost(self) -> float:
        return self._cost

    @override
    def apply(
        self,
        base_modifiers: list[ProcessedModifier],
        wanted_modifiers: list[int],
        item: Item,
    ) -> dict[Item, float] | None:
        if item.rarity() != Rarity.MAGIC:
            return None

        prefix_mods = item.get_prefix_modifiers()
        suffix_mods = item.get_suffix_modifiers()
        prefix_weight = get_prefix_weight(base_modifiers, prefix_mods)
        suffix_weight = get_suffix_weight(base_modifiers, suffix_mods)
        current_modifier_names = get_modifier_names(
            base_modifiers, prefix_mods
        ) | get_modifier_names(base_modifiers, suffix_mods)

        pre_odds, suf_odds = 0.5, 0.5

        probabilities: dict[Item, float] = {}
        for idx, modifier in enumerate(base_modifiers):
            odds = pre_odds if modifier.affix == "prefix" else suf_odds

            if modifier.modifier_name in current_modifier_names or odds == 0.0:
                continue

            new_item = item.clone()
            if modifier.affix == "prefix":
                odds = (modifier.weight / prefix_weight) * odds
                new_item.add_prefix(idx)
                new_item.update_rarity(Rarity.RARE)
                probabilities[new_item] = probabilities.get(new_item, 0.0) + odds
            else:
                odds = (modifier.weight / suffix_weight) * odds
                new_item.add_suffix(idx)
                new_item.update_rarity(Rarity.RARE)
                probabilities[new_item] = probabilities.get(new_item, 0.0) + odds

        return probabilities if probabilities else None


class Alchemy(Currency):
    def __init__(self, cost: float) -> None:
        super().__init__()
        self._cost: float = cost

    @override
    def get_name(self) -> str:
        return "alchemy"

    @override
    def get_cost(self) -> float:
        return self._cost

    @override
    def apply(
        self,
        base_modifiers: list[ProcessedModifier],
        wanted_modifiers: list[int],
        item: Item,
    ) -> dict[Item, float] | None:
        if item.rarity() != Rarity.NORMAL:
            return None

        max_mods = item.max_prefix_slots + item.max_suffix_slots
        if max_mods == MAX_ITEM_MODIFIERS:
            item_mod_count_weights = {4: 8 / 12, 5: 3 / 12, 6: 1 / 12}
        else:
            # Jewels etc with 2/2 slots
            item_mod_count_weights = {3: 1 / 2, 4: 1 / 2}

        # Separate wanted mods by affix type
        wanted_prefix_indices = [
            i
            for i in wanted_modifiers
            if i < len(base_modifiers) and base_modifiers[i].affix == "prefix"
        ]
        wanted_suffix_indices = [
            i
            for i in wanted_modifiers
            if i < len(base_modifiers) and base_modifiers[i].affix == "suffix"
        ]

        # Get total weights for probability calculations
        total_prefix_weight = sum(
            m.weight for m in base_modifiers if m.affix == "prefix"
        )
        total_suffix_weight = sum(
            m.weight for m in base_modifiers if m.affix == "suffix"
        )

        wanted_prefix_weight = sum(
            base_modifiers[i].weight for i in wanted_prefix_indices
        )
        wanted_suffix_weight = sum(
            base_modifiers[i].weight for i in wanted_suffix_indices
        )

        unwanted_prefix_weight = total_prefix_weight - wanted_prefix_weight
        unwanted_suffix_weight = total_suffix_weight - wanted_suffix_weight

        if total_prefix_weight == 0 and total_suffix_weight == 0:
            return None

        probabilities: dict[Item, float] = {}
        from .constants import UNWANTED_MODIFIER
        from math import comb

        def get_affix_split_prob(
            total_mods: int, prefix_count: int, max_pre: int, max_suf: int
        ) -> float:
            """Get probability of prefix_count prefixes out of total_mods, with 50/50 distribution."""
            suffix_count = total_mods - prefix_count
            if prefix_count < 0 or suffix_count < 0:
                return 0.0
            if prefix_count > max_pre or suffix_count > max_suf:
                return 0.0
            # Binomial distribution with p=0.5, but we need to renormalize for valid splits only
            return comb(total_mods, prefix_count) * (0.5**total_mods)

        def calc_sequential_prob(
            wanted_combo: tuple[int, ...],
            num_slots: int,
            total_weight: float,
            all_wanted_indices: list[int],
        ) -> float:
            """
            Calculate probability of hitting exactly the mods in wanted_combo out of num_slots rolls.

            wanted_combo: the specific wanted mods we want to hit
            num_slots: how many mods we're rolling (e.g., 2 prefixes)
            total_weight: total weight of all mods of this affix type
            all_wanted_indices: all wanted mods of this affix type
            """
            if num_slots == 0:
                return 1.0 if len(wanted_combo) == 0 else 0.0
            if len(wanted_combo) > num_slots:
                return 0.0

            # We need exactly len(wanted_combo) hits and (num_slots - len(wanted_combo)) misses
            # Approximate: probability = P(hit each wanted) × P(miss all other wanted for remaining slots)

            prob = 1.0
            remaining_weight = total_weight

            # Probability of hitting each wanted mod in sequence
            for wanted_idx in wanted_combo:
                if remaining_weight <= 0:
                    return 0.0
                mod_weight = base_modifiers[wanted_idx].weight
                prob *= mod_weight / remaining_weight
                remaining_weight -= mod_weight

            # For remaining slots, need to NOT hit any remaining wanted mods
            remaining_wanted_weight = sum(
                base_modifiers[i].weight
                for i in all_wanted_indices
                if i not in wanted_combo
            )

            for _ in range(num_slots - len(wanted_combo)):
                if remaining_weight <= 0:
                    break
                # Probability of hitting an unwanted mod (not in remaining wanted)
                unwanted_weight = remaining_weight - remaining_wanted_weight
                if unwanted_weight < 0:
                    unwanted_weight = 0
                prob *= unwanted_weight / remaining_weight
                # Reduce remaining weight (approximate - assume we remove average unwanted weight)
                if unwanted_weight > 0 and remaining_weight > remaining_wanted_weight:
                    remaining_weight -= (
                        remaining_weight - remaining_wanted_weight
                    ) / max(1, num_slots - len(wanted_combo))

            # Multiply by number of orderings for wanted mods (they can appear in any order)
            # and by combinations for unwanted slots
            num_wanted = len(wanted_combo)
            num_unwanted = num_slots - num_wanted
            if num_wanted > 0 and num_slots > 0:
                # Ways to arrange which slots get wanted mods
                prob *= comb(num_slots, num_wanted)

            return prob

        for mod_count, count_weight in item_mod_count_weights.items():
            # Calculate valid affix splits and their probabilities
            valid_splits: list[tuple[int, int, float]] = []
            total_split_prob = 0.0

            for prefix_count in range(min(mod_count, item.max_prefix_slots) + 1):
                suffix_count = mod_count - prefix_count
                if suffix_count < 0 or suffix_count > item.max_suffix_slots:
                    continue
                split_prob = get_affix_split_prob(
                    mod_count,
                    prefix_count,
                    item.max_prefix_slots,
                    item.max_suffix_slots,
                )
                if split_prob > 0:
                    valid_splits.append((prefix_count, suffix_count, split_prob))
                    total_split_prob += split_prob

            # Renormalize split probabilities (to handle capping)
            if total_split_prob == 0:
                continue

            for prefix_count, suffix_count, split_prob in valid_splits:
                normalized_split_prob = split_prob / total_split_prob

                # Enumerate all combinations of wanted mods that fit
                max_wanted_pre = min(prefix_count, len(wanted_prefix_indices))
                max_wanted_suf = min(suffix_count, len(wanted_suffix_indices))

                for num_wanted_pre in range(max_wanted_pre + 1):
                    for num_wanted_suf in range(max_wanted_suf + 1):
                        for wanted_pre_combo in combinations(
                            wanted_prefix_indices, num_wanted_pre
                        ):
                            for wanted_suf_combo in combinations(
                                wanted_suffix_indices, num_wanted_suf
                            ):
                                pre_prob = calc_sequential_prob(
                                    wanted_pre_combo,
                                    prefix_count,
                                    total_prefix_weight,
                                    wanted_prefix_indices,
                                )
                                suf_prob = calc_sequential_prob(
                                    wanted_suf_combo,
                                    suffix_count,
                                    total_suffix_weight,
                                    wanted_suffix_indices,
                                )

                                combo_prob = pre_prob * suf_prob
                                if combo_prob == 0:
                                    continue

                                total_prob = (
                                    count_weight * normalized_split_prob * combo_prob
                                )

                                # Build the item state
                                new_item = item.clone()
                                new_item.update_rarity(Rarity.RARE)

                                # Add wanted mods
                                for idx in wanted_pre_combo:
                                    new_item.add_prefix(idx)
                                for idx in wanted_suf_combo:
                                    new_item.add_suffix(idx)

                                # Fill remaining slots with UNWANTED_MODIFIER
                                for _ in range(prefix_count - len(wanted_pre_combo)):
                                    new_item.add_prefix(UNWANTED_MODIFIER)
                                for _ in range(suffix_count - len(wanted_suf_combo)):
                                    new_item.add_suffix(UNWANTED_MODIFIER)

                                probabilities[new_item] = (
                                    probabilities.get(new_item, 0.0) + total_prob
                                )

        # Normalize probabilities to sum to 1 (approximation may not be exact)
        total = sum(probabilities.values())
        if total > 0 and abs(total - 1.0) > 1e-9:
            for item_key in probabilities:
                probabilities[item_key] /= total

        return probabilities if probabilities else None


class Exalt(Currency):
    def __init__(self, cost: float) -> None:
        super().__init__()
        self._cost: float = cost

    @override
    def get_name(self) -> str:
        return "exalt"

    @override
    def get_cost(self) -> float:
        return self._cost

    @override
    def apply(
        self,
        base_modifiers: list[ProcessedModifier],
        wanted_modifiers: list[int],
        item: Item,
    ) -> dict[Item, float] | None:
        if item.rarity() != Rarity.RARE:
            return None

        prefix_mods = item.get_prefix_modifiers()
        suffix_mods = item.get_suffix_modifiers()

        can_add_prefix = len(prefix_mods) < item.max_prefix_slots
        can_add_suffix = len(suffix_mods) < item.max_suffix_slots

        prefix_weight = get_prefix_weight(base_modifiers, prefix_mods)
        suffix_weight = get_suffix_weight(base_modifiers, suffix_mods)

        can_add_prefix = can_add_prefix and prefix_weight > 0
        can_add_suffix = can_add_suffix and suffix_weight > 0

        if not can_add_prefix and not can_add_suffix:
            return None

        if can_add_prefix and can_add_suffix:
            pre_odds, suf_odds = 0.5, 0.5
        elif can_add_prefix:
            pre_odds, suf_odds = 1.0, 0.0
        else:
            pre_odds, suf_odds = 0.0, 1.0

        current_modifier_names = get_modifier_names(
            base_modifiers, prefix_mods
        ) | get_modifier_names(base_modifiers, suffix_mods)

        probabilities: dict[Item, float] = {}

        for idx, modifier in enumerate(base_modifiers):
            if modifier.modifier_name in current_modifier_names:
                continue

            if modifier.affix == "prefix" and pre_odds > 0:
                new_item = item.clone()
                new_item.add_prefix(idx)
                prob = pre_odds * (modifier.weight / prefix_weight)
                probabilities[new_item] = probabilities.get(new_item, 0.0) + prob
            elif modifier.affix == "suffix" and suf_odds > 0:
                new_item = item.clone()
                new_item.add_suffix(idx)
                prob = suf_odds * (modifier.weight / suffix_weight)
                probabilities[new_item] = probabilities.get(new_item, 0.0) + prob

        return probabilities if probabilities else None


class Alteration(Currency):
    def __init__(self, cost: float) -> None:
        super().__init__()
        self._cost: float = cost

    def get_reroll_base(self, item: Item) -> Item:
        original_fracture_mods = item.fractured_modifiers.copy()
        new_item = Item()
        new_item.update_rarity(Rarity.MAGIC)
        new_item.set_fractured_modifiers(original_fracture_mods)
        for mod in original_fracture_mods:
            if mod in item.get_prefix_modifiers():
                new_item.add_prefix(mod)
            elif mod in item.get_suffix_modifiers():
                new_item.add_suffix(mod)
        return new_item

    @override
    def get_name(self) -> str:
        return "alteration"

    @override
    def get_cost(self) -> float:
        return self._cost / 2

    @override
    def apply(
        self,
        base_modifiers: list[ProcessedModifier],
        wanted_modifiers: list[int],
        item: Item,
    ) -> dict[Item, float] | None:
        prefix_mods = item.get_prefix_modifiers()
        suffix_mods = item.get_suffix_modifiers()
        prefix_weight = get_prefix_weight(base_modifiers, prefix_mods)
        suffix_weight = get_suffix_weight(base_modifiers, suffix_mods)

        if item.rarity() != Rarity.MAGIC:
            return None

        if item != self.get_reroll_base(item):
            return {self.get_reroll_base(item): 1.0}

        probabilities: dict[Item, float] = {}

        base_item = self.get_reroll_base(item)
        has_fractured_prefix = any(
            m in item.prefix_modifiers for m in item.fractured_modifiers
        )
        has_fractured_suffix = any(
            m in item.suffix_modifiers for m in item.fractured_modifiers
        )

        if has_fractured_prefix and has_fractured_suffix:
            return {base_item: 1.0}
        if has_fractured_prefix:
            for idx, modifier in enumerate(base_modifiers):
                if modifier.affix != "suffix":
                    continue
                new_item = base_item.clone()
                new_item.add_suffix(idx)
                prob = modifier.weight / suffix_weight
                probabilities[new_item] = probabilities.get(new_item, 0.0) + prob
        elif has_fractured_suffix:
            for idx, modifier in enumerate(base_modifiers):
                if modifier.affix != "prefix":
                    continue
                new_item = base_item.clone()
                new_item.add_prefix(idx)
                prob = modifier.weight / prefix_weight
                probabilities[new_item] = probabilities.get(new_item, 0.0) + prob
        else:
            clean_item = Item()

            for idx, modifier in enumerate(base_modifiers):
                if modifier.affix != "prefix":
                    continue
                new_item = clean_item.clone()
                new_item.add_prefix(idx)
                new_item.update_rarity(Rarity.MAGIC)
                prob = 0.25 * (modifier.weight / prefix_weight)
                probabilities[new_item] = probabilities.get(new_item, 0.0) + prob

            # Add single suffix -> 25% chance
            for idx, modifier in enumerate(base_modifiers):
                if modifier.affix != "suffix":
                    continue
                new_item = clean_item.clone()
                new_item.add_suffix(idx)
                new_item.update_rarity(Rarity.MAGIC)
                prob = 0.25 * (modifier.weight / suffix_weight)
                probabilities[new_item] = probabilities.get(new_item, 0.0) + prob

            # Add prefix + suffix combo -> 50% chance
            for p_idx, prefix in enumerate(base_modifiers):
                for s_idx, suffix in enumerate(base_modifiers):
                    if prefix.affix != "prefix" or suffix.affix != "suffix":
                        continue
                    new_item = clean_item.clone()
                    new_item.update_rarity(Rarity.MAGIC)
                    new_item.add_prefix(p_idx)
                    new_item.add_suffix(s_idx)
                    prob = (
                        0.5
                        * (prefix.weight / prefix_weight)
                        * (suffix.weight / suffix_weight)
                    )
                    probabilities[new_item] = probabilities.get(new_item, 0.0) + prob

        return probabilities if probabilities else None


class FracturingOrb(Currency):
    def __init__(self, cost: float) -> None:
        super().__init__()
        self._cost: float = cost

    @override
    def get_name(self) -> str:
        return "fracturing_orb"

    @override
    def get_cost(self) -> float:
        return self._cost

    @override
    def apply(
        self,
        base_modifiers: list[ProcessedModifier],
        wanted_modifiers: list[int],
        item: Item,
    ) -> dict[Item, float] | None:
        if item.rarity() != Rarity.RARE or len(item.fractured_modifiers):
            return None

        all_mods = item.get_prefix_modifiers() + item.get_suffix_modifiers()
        if not all_mods or len(all_mods) < 4:
            return None

        wanted_mods_on_item = [m for m in all_mods if m in wanted_modifiers]
        if not wanted_mods_on_item:
            return None

        mod_frac_odds = 1.0 / len(all_mods)
        probabilities: dict[Item, float] = {}

        for mod_idx in all_mods:
            fractured_item = item.clone()
            if mod_idx in wanted_modifiers:
                fractured_item.add_fractured_modifier(mod_idx)
            else:
                fractured_item = Item()

            probabilities[fractured_item] = (
                probabilities.get(fractured_item, 0.0) + mod_frac_odds
            )
        return probabilities if probabilities else None


class Imprint(Currency):
    def __init__(self, cost: float) -> None:
        super().__init__()
        self._cost: float = cost

    @override
    def get_name(self) -> str:
        return "imprint"

    @override
    def get_cost(self) -> float:
        return self._cost / 2  # applied twice

    @override
    def apply(
        self,
        base_modifiers: list[ProcessedModifier],
        wanted_modifiers: list[int],
        item: Item,
    ) -> dict[Item, float] | None:
        if item.rarity() != Rarity.MAGIC and not item.has_imprint():
            return None

        if item.fractured_modifiers:
            return None

        wanted_mod_count = 0
        for mod in item.get_prefix_modifiers() + item.get_suffix_modifiers():
            if mod in wanted_modifiers:
                wanted_mod_count += 1
        if wanted_mod_count == 0:
            return None

        if item.has_imprint() and item.imprint_state is not None:
            new_item = item.imprint_state.clone()
            new_item.clear_imprint()
            return {new_item: 1.0}

        imprinted_item = item.clone()
        imprinted_item.imprint(item)
        return {imprinted_item: 1.0}


class Annul(Currency):
    def __init__(self, cost: float) -> None:
        super().__init__()
        self._cost: float = cost

    @override
    def get_name(self) -> str:
        return "annul"

    @override
    def get_cost(self) -> float:
        return self._cost

    @override
    def apply(
        self,
        base_modifiers: list[ProcessedModifier],
        wanted_modifiers: list[int],
        item: Item,
    ) -> dict[Item, float] | None:
        if item.rarity() == Rarity.NORMAL:
            return None

        has_suffix_lock = MetaMod.SUFFIXES_CANNOT_BE_CHANGED in item.prefix_modifiers
        has_prefix_lock = MetaMod.PREFIXES_CANNOT_BE_CHANGED in item.suffix_modifiers

        if has_suffix_lock or has_prefix_lock:
            return self._handle_meta_mod_annul(item, wanted_modifiers, has_prefix_lock)

        unwanted_mod_count = 0
        wanted_mod_count = 0
        for mod in item.get_prefix_modifiers() + item.get_suffix_modifiers():
            if mod not in wanted_modifiers:
                unwanted_mod_count += 1
            else:
                wanted_mod_count += 1

        if (
            unwanted_mod_count == 0
            or wanted_mod_count == 0
            or unwanted_mod_count + wanted_mod_count <= 1
        ):
            return None

        if unwanted_mod_count >= 2:
            return None

        total_mod_count = len(item.get_prefix_modifiers()) + len(
            item.get_suffix_modifiers()
        )
        prob = 1.0 / total_mod_count
        probabilities: dict[Item, float] = {}
        fresh_item = Item()
        for mod_idx in item.get_prefix_modifiers():
            if mod_idx in wanted_modifiers:
                probabilities[fresh_item] = probabilities.get(fresh_item, 0.0) + prob
            else:
                new_item = item.clone()
                new_item.remove_prefix(mod_idx)
                probabilities[new_item] = probabilities.get(new_item, 0.0) + prob
        for mod_idx in item.get_suffix_modifiers():
            if mod_idx in wanted_modifiers:
                probabilities[fresh_item] = probabilities.get(fresh_item, 0.0) + prob
            else:
                new_item = item.clone()
                new_item.remove_suffix(mod_idx)
                probabilities[new_item] = probabilities.get(new_item, 0.0) + prob

        return probabilities if probabilities else None

    def _handle_meta_mod_annul(
        self, item: Item, wanted_modifiers: list[int], has_prefix_lock: bool
    ) -> dict[Item, float] | None:
        if has_prefix_lock:
            annullable_mods = [
                m
                for m in item.get_suffix_modifiers()
                if m not in item.fractured_modifiers
            ]
        else:
            annullable_mods = [
                m
                for m in item.get_prefix_modifiers()
                if m not in item.fractured_modifiers
            ]

        if not annullable_mods:
            return None

        unwanted_count = sum(
            1 for mod in annullable_mods if mod not in wanted_modifiers
        )
        if unwanted_count == 0:
            return None

        prob = 1.0 / len(annullable_mods)
        probabilities: dict[Item, float] = {}
        fresh_item = Item()

        for mod_idx in annullable_mods:
            if mod_idx in wanted_modifiers:
                probabilities[fresh_item] = probabilities.get(fresh_item, 0.0) + prob
            else:
                new_item = item.clone()
                if has_prefix_lock:
                    new_item.remove_suffix(mod_idx)
                else:
                    new_item.remove_prefix(mod_idx)
                probabilities[new_item] = probabilities.get(new_item, 0.0) + prob

        return probabilities if probabilities else None


class PrefixToSuffix(Currency):
    def __init__(self, cost: float) -> None:
        super().__init__()
        self._cost: float = cost

    @override
    def get_name(self) -> str:
        return "prefix_to_suffix"

    @override
    def get_cost(self) -> float:
        return self._cost

    @override
    def apply(
        self,
        base_modifiers: list[ProcessedModifier],
        wanted_modifiers: list[int],
        item: Item,
    ) -> dict[Item, float] | None:
        prefix_mods = item.get_prefix_modifiers()
        suffix_mods = item.get_suffix_modifiers()
        suffix_weight = get_suffix_weight(base_modifiers, suffix_mods)

        if len(suffix_mods) >= item.max_suffix_slots or item.rarity() != Rarity.RARE:
            return None

        # Filter out fractured prefixes - they can't be removed
        removable_prefixes = [
            m for m in prefix_mods if m not in item.fractured_modifiers
        ]
        if not removable_prefixes:
            return None

        has_unwanted_prefix = any(
            mod not in wanted_modifiers for mod in removable_prefixes
        )
        if not has_unwanted_prefix:
            return None

        current_suffix_names = get_modifier_names(base_modifiers, suffix_mods)
        has_wanted_suffix_available = any(
            idx in wanted_modifiers
            and base_modifiers[idx].affix == "suffix"
            and base_modifiers[idx].modifier_name not in current_suffix_names
            for idx in wanted_modifiers
        )
        if not has_wanted_suffix_available:
            return None

        probabilities: dict[Item, float] = {}
        for mod_idx in removable_prefixes:
            new_item = item.clone()
            prob = 1 / len(removable_prefixes)
            new_item.remove_prefix(mod_idx)
            if mod_idx in wanted_modifiers:
                clean_item = Item()
                probabilities[clean_item] = probabilities.get(clean_item, 0.0) + prob
            else:
                for s_idx, suffix in enumerate(base_modifiers):
                    if suffix.affix != "suffix":
                        continue
                    if suffix.modifier_name in current_suffix_names:
                        continue
                    new_item_2 = new_item.clone()
                    new_item_2.add_suffix(s_idx)
                    prob_2 = prob * (suffix.weight / suffix_weight)
                    probabilities[new_item_2] = (
                        probabilities.get(new_item_2, 0.0) + prob_2
                    )

        return probabilities if probabilities else None


class SuffixToPrefix(Currency):
    def __init__(self, cost: float) -> None:
        super().__init__()
        self._cost: float = cost

    @override
    def get_name(self) -> str:
        return "suffix_to_prefix"

    @override
    def get_cost(self) -> float:
        return self._cost

    @override
    def apply(
        self,
        base_modifiers: list[ProcessedModifier],
        wanted_modifiers: list[int],
        item: Item,
    ) -> dict[Item, float] | None:
        prefix_mods = item.get_prefix_modifiers()
        suffix_mods = item.get_suffix_modifiers()
        prefix_weight = get_prefix_weight(base_modifiers, prefix_mods)

        if len(prefix_mods) >= item.max_prefix_slots or item.rarity() != Rarity.RARE:
            return None

        # Filter out fractured suffixes - they can't be removed
        removable_suffixes = [
            m for m in suffix_mods if m not in item.fractured_modifiers
        ]
        if not removable_suffixes:
            return None

        has_unwanted_suffix = any(
            mod not in wanted_modifiers for mod in removable_suffixes
        )
        if not has_unwanted_suffix:
            return None

        current_prefix_names = get_modifier_names(base_modifiers, prefix_mods)
        has_wanted_prefix_available = any(
            idx in wanted_modifiers
            and base_modifiers[idx].affix == "prefix"
            and base_modifiers[idx].modifier_name not in current_prefix_names
            for idx in wanted_modifiers
        )
        if not has_wanted_prefix_available:
            return None

        probabilities: dict[Item, float] = {}
        for mod_idx in removable_suffixes:
            new_item = item.clone()
            prob = 1 / len(removable_suffixes)
            new_item.remove_suffix(mod_idx)
            if mod_idx in wanted_modifiers:
                clean_item = Item()
                probabilities[clean_item] = probabilities.get(clean_item, 0.0) + prob
            else:
                for p_idx, prefix in enumerate(base_modifiers):
                    if prefix.affix != "prefix":
                        continue
                    if prefix.modifier_name in current_prefix_names:
                        continue
                    new_item_2 = new_item.clone()
                    new_item_2.add_prefix(p_idx)
                    prob_2 = prob * (prefix.weight / prefix_weight)
                    probabilities[new_item_2] = (
                        probabilities.get(new_item_2, 0.0) + prob_2
                    )

        return probabilities if probabilities else None


class SuffixesCannotBeChanged(Currency):
    def __init__(self, cost: float) -> None:
        super().__init__()
        self._cost: float = cost

    @override
    def get_name(self) -> str:
        return "suffixes_cannot_be_changed"

    @override
    def get_cost(self) -> float:
        return self._cost

    @override
    def apply(
        self,
        base_modifiers: list[ProcessedModifier],
        wanted_modifiers: list[int],
        item: Item,
    ) -> dict[Item, float] | None:
        if item.rarity() != Rarity.RARE:
            return None

        prefix_mods = item.get_prefix_modifiers()
        suffix_mods = item.get_suffix_modifiers()

        if len(prefix_mods) >= item.max_prefix_slots:
            return None

        has_wanted_suffix = any(mod in wanted_modifiers for mod in suffix_mods)
        has_unwanted_suffix = any(mod not in wanted_modifiers for mod in suffix_mods)

        if not has_wanted_suffix or has_unwanted_suffix:
            return None

        new_item = item.clone()
        new_item.add_prefix(MetaMod.SUFFIXES_CANNOT_BE_CHANGED)
        return {new_item: 1.0}


class PrefixesCannotBeChanged(Currency):
    def __init__(self, cost: float) -> None:
        super().__init__()
        self._cost: float = cost

    @override
    def get_name(self) -> str:
        return "prefixes_cannot_be_changed"

    @override
    def get_cost(self) -> float:
        return self._cost

    @override
    def apply(
        self,
        base_modifiers: list[ProcessedModifier],
        wanted_modifiers: list[int],
        item: Item,
    ) -> dict[Item, float] | None:
        if item.rarity() != Rarity.RARE:
            return None

        prefix_mods = item.get_prefix_modifiers()
        suffix_mods = item.get_suffix_modifiers()

        if len(suffix_mods) >= item.max_suffix_slots:
            return None

        has_wanted_prefix = any(mod in wanted_modifiers for mod in prefix_mods)
        has_unwanted_prefix = any(mod not in wanted_modifiers for mod in prefix_mods)

        if not has_wanted_prefix or has_unwanted_prefix:
            return None

        new_item = item.clone()
        new_item.add_suffix(MetaMod.PREFIXES_CANNOT_BE_CHANGED)
        return {new_item: 1.0}


def get_prefix_weight(
    base_modifiers: list[ProcessedModifier], prefix_modifiers: list[int]
) -> float:
    used_names = get_modifier_names(base_modifiers, prefix_modifiers)
    weight = 0.0
    for modifier in base_modifiers:
        if modifier.modifier_name in used_names or modifier.affix != "prefix":
            continue
        weight += modifier.weight
    return weight


def get_suffix_weight(
    base_modifiers: list[ProcessedModifier], suffix_modifiers: list[int]
) -> float:
    used_names = get_modifier_names(base_modifiers, suffix_modifiers)
    weight = 0.0
    for modifier in base_modifiers:
        if modifier.modifier_name in used_names or modifier.affix != "suffix":
            continue
        weight += modifier.weight
    return weight


def get_modifier_names(
    base_modifiers: list[ProcessedModifier], modifiers: list[int]
) -> set[str]:
    names: set[str] = set()
    for index in modifiers:
        if 0 <= index < len(base_modifiers):
            names.add(base_modifiers[index].modifier_name)
    return names
