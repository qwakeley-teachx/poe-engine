import pytest

from poe_engine.constants import Rarity
from poe_engine.currencies import (
    Alchemy,
    Augmentation,
    Exalt,
    Regal,
    Scour,
    Transmutation,
)
from poe_engine.item import Item
from poe_engine.parser import ProcessedModifier


@pytest.fixture
def prefix_mod() -> ProcessedModifier:
    return ProcessedModifier(
        modifier_name="Prefix Mod",
        affix="prefix",
        weight=100,
        tier=1,
        values="1-10",
        mtypes=["test"],
    )


@pytest.fixture
def suffix_mod() -> ProcessedModifier:
    return ProcessedModifier(
        modifier_name="Suffix Mod",
        affix="suffix",
        weight=100,
        tier=1,
        values="1-10",
        mtypes=["test"],
    )


@pytest.fixture
def base_modifiers(
    prefix_mod: ProcessedModifier, suffix_mod: ProcessedModifier
) -> list[ProcessedModifier]:
    return [prefix_mod, suffix_mod]


class TestTransmutation:
    def test_get_name(self) -> None:
        currency = Transmutation(1)
        assert currency.get_name() == "transmutation"

    def test_get_cost(self) -> None:
        currency = Transmutation(5)
        assert currency.get_cost() == 5

    def test_get_cost_float(self) -> None:
        currency = Transmutation(5.0)
        assert currency.get_cost() == 5.0

    def test_apply_to_normal_item_no_mods(
        self, base_modifiers: list[ProcessedModifier]
    ) -> None:
        currency = Transmutation(1)
        item = Item()
        wanted_mods: list[int] = []

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        assert len(result) > 0
        for outcome_item, prob in result.items():
            assert prob > 0
            assert prob <= 1
            assert outcome_item.rarity() == Rarity.MAGIC

    def test_apply_to_magic_item_returns_none(
        self, base_modifiers: list[ProcessedModifier]
    ) -> None:
        currency = Transmutation(1)
        item = Item()
        item.update_rarity(Rarity.MAGIC)
        wanted_mods: list[int] = []

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is None

    def test_apply_to_item_with_mods_returns_none(
        self, base_modifiers: list[ProcessedModifier]
    ) -> None:
        currency = Transmutation(1)
        item = Item()
        item.add_prefix(0)
        wanted_mods: list[int] = []

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is None

    def test_apply_probabilities_sum_to_one(
        self, base_modifiers: list[ProcessedModifier]
    ) -> None:
        currency = Transmutation(1)
        item = Item()
        wanted_mods: list[int] = []

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        total_prob = sum(result.values())
        assert abs(total_prob - 1.0) < 1e-6

    def test_50_50_prefix_suffix_split(
        self, base_modifiers: list[ProcessedModifier]
    ) -> None:
        currency = Transmutation(1)
        item = Item()
        wanted_mods: list[int] = []

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        prefix_prob = 0.0
        suffix_prob = 0.0
        for outcome_item, prob in result.items():
            if len(outcome_item.get_prefix_modifiers()) >= 1:
                prefix_prob += prob
            if len(outcome_item.get_suffix_modifiers()) >= 1:
                suffix_prob += prob

        assert abs(prefix_prob - suffix_prob) < 1e-6

    def test_apply_with_empty_mods_returns_none(self) -> None:
        """Test transmutation returns None when base_modifiers is empty."""
        currency = Transmutation(1)
        item = Item()
        wanted_mods: list[int] = []
        base_modifiers: list[ProcessedModifier] = []

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is None


class TestAugmentation:
    def test_get_name(self) -> None:
        currency = Augmentation(1)
        assert currency.get_name() == "augmentation"

    def test_get_cost(self) -> None:
        currency = Augmentation(10)
        assert currency.get_cost() == 10

    def test_get_cost_float(self) -> None:
        currency = Augmentation(10.0)
        assert currency.get_cost() == 10.0

    def test_apply_to_magic_item_with_one_prefix(
        self, base_modifiers: list[ProcessedModifier]
    ) -> None:
        """Test augmentation on magic item with one prefix."""
        currency = Augmentation(1)
        item = Item()
        item.update_rarity(Rarity.MAGIC)
        item.add_prefix(0)
        wanted_mods: list[int] = []

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        assert len(result) > 0
        for outcome_item in result.keys():
            assert outcome_item.rarity() == Rarity.MAGIC
            assert len(outcome_item.get_prefix_modifiers()) == 1
            assert len(outcome_item.get_suffix_modifiers()) == 1

    def test_apply_to_normal_item_returns_none(
        self, base_modifiers: list[ProcessedModifier]
    ) -> None:
        currency = Augmentation(1)
        item = Item()
        wanted_mods: list[int] = []

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is None

    def test_apply_to_rare_item_returns_none(
        self, base_modifiers: list[ProcessedModifier]
    ) -> None:
        currency = Augmentation(1)
        item = Item()
        item.update_rarity(Rarity.RARE)
        wanted_mods: list[int] = []

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is None

    def test_apply_to_full_item_returns_none(
        self, base_modifiers: list[ProcessedModifier]
    ) -> None:
        currency = Augmentation(1)
        item = Item()
        item.update_rarity(Rarity.MAGIC)
        item.add_prefix(0)
        item.add_suffix(1)
        wanted_mods: list[int] = []

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is None

    def test_apply_with_all_mods_present_returns_none(
        self, prefix_mod: ProcessedModifier, suffix_mod: ProcessedModifier
    ) -> None:
        currency = Augmentation(1)
        item = Item()
        item.update_rarity(Rarity.MAGIC)
        item.add_prefix(0)
        wanted_mods: list[int] = []

        duplicate_suffix = ProcessedModifier(
            modifier_name=suffix_mod.modifier_name,
            affix="suffix",
            weight=100,
            tier=1,
            values="1-10",
            mtypes=["test"],
        )
        base_modifiers_duplicate = [prefix_mod, duplicate_suffix]

        item.add_suffix(1)

        result = currency.apply(base_modifiers_duplicate, wanted_mods, item)

        assert result is None

    def test_apply_probabilities_sum_to_one(
        self, base_modifiers: list[ProcessedModifier]
    ) -> None:
        currency = Augmentation(1)
        item = Item()
        item.update_rarity(Rarity.MAGIC)
        item.add_prefix(0)
        wanted_mods: list[int] = []

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        total_prob = sum(result.values())
        assert abs(total_prob - 1.0) < 1e-6


class TestRegal:
    def test_get_name(self) -> None:
        currency = Regal(1)
        assert currency.get_name() == "regal"

    def test_get_cost(self) -> None:
        currency = Regal(15)
        assert currency.get_cost() == 15

    def test_apply_to_magic_item_with_one_prefix(
        self, base_modifiers: list[ProcessedModifier]
    ) -> None:
        currency = Regal(1)
        item = Item()
        item.update_rarity(Rarity.MAGIC)
        item.add_prefix(0)
        wanted_mods: list[int] = []

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        assert len(result) > 0
        for outcome_item in result.keys():
            assert outcome_item.rarity() == Rarity.RARE
            assert len(outcome_item.get_prefix_modifiers()) == 1
            assert len(outcome_item.get_suffix_modifiers()) == 1

    def test_apply_to_magic_item_with_one_suffix(
        self, base_modifiers: list[ProcessedModifier]
    ) -> None:
        currency = Regal(1)
        item = Item()
        item.update_rarity(Rarity.MAGIC)
        item.add_suffix(1)
        wanted_mods: list[int] = []

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        assert len(result) > 0
        for outcome_item in result.keys():
            assert outcome_item.rarity() == Rarity.RARE
            assert len(outcome_item.get_prefix_modifiers()) == 1
            assert len(outcome_item.get_suffix_modifiers()) == 1

    def test_apply_to_normal_item_returns_none(
        self, base_modifiers: list[ProcessedModifier]
    ) -> None:
        currency = Regal(1)
        item = Item()
        wanted_mods: list[int] = []

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is None

    def test_apply_to_rare_item_returns_none(
        self, base_modifiers: list[ProcessedModifier]
    ) -> None:
        currency = Regal(1)
        item = Item()
        item.update_rarity(Rarity.RARE)
        wanted_mods: list[int] = []

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is None

    def test_apply_to_full_magic_returns_none(
        self, base_modifiers: list[ProcessedModifier]
    ) -> None:
        currency = Regal(1)
        item = Item()
        item.update_rarity(Rarity.MAGIC)
        item.add_prefix(0)
        item.add_suffix(1)
        wanted_mods: list[int] = []

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is None

    def test_apply_probabilities_sum_correctly(
        self, base_modifiers: list[ProcessedModifier]
    ) -> None:
        currency = Regal(1)
        item = Item()
        item.update_rarity(Rarity.MAGIC)
        item.add_prefix(0)
        wanted_mods: list[int] = []

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        total_prob = sum(result.values())
        assert abs(total_prob - 0.5) < 1e-6


class TestScour:
    def test_get_name(self) -> None:
        currency = Scour(1)
        assert currency.get_name() == "scour"

    def test_get_cost(self) -> None:
        currency = Scour(2)
        assert currency.get_cost() == 2

    def test_apply_to_normal_item_returns_none(
        self, base_modifiers: list[ProcessedModifier]
    ) -> None:
        currency = Scour(1)
        item = Item()
        wanted_mods: list[int] = []

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is None

    def test_apply_to_magic_item(self, base_modifiers: list[ProcessedModifier]) -> None:
        currency = Scour(1)
        item = Item()
        item.update_rarity(Rarity.MAGIC)
        item.add_prefix(0)
        wanted_mods: list[int] = []

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        assert len(result) == 1
        new_item = next(iter(result.keys()))
        assert new_item.rarity() == Rarity.NORMAL
        assert new_item.get_prefix_modifiers() == []
        assert new_item.get_suffix_modifiers() == []
        assert result[new_item] == 1.0

    def test_apply_to_rare_item(self, base_modifiers: list[ProcessedModifier]) -> None:
        currency = Scour(1)
        item = Item()
        item.update_rarity(Rarity.RARE)
        item.add_prefix(0)
        item.add_suffix(1)
        wanted_mods: list[int] = []

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        assert len(result) == 1
        new_item = next(iter(result.keys()))
        assert new_item.rarity() == Rarity.NORMAL
        assert new_item.get_prefix_modifiers() == []
        assert new_item.get_suffix_modifiers() == []


class TestAlchemy:
    def test_get_name(self) -> None:
        currency = Alchemy(1)
        assert currency.get_name() == "alchemy"

    def test_get_cost(self) -> None:
        currency = Alchemy(5)
        assert currency.get_cost() == 5

    def test_get_cost_float(self) -> None:
        currency = Alchemy(5.5)
        assert currency.get_cost() == 5.5

    def test_apply_to_normal_item(
        self, base_modifiers: list[ProcessedModifier]
    ) -> None:
        currency = Alchemy(1)
        item = Item()
        wanted_mods: list[int] = []

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        assert len(result) > 0
        for outcome_item, prob in result.items():
            assert prob > 0
            assert prob <= 1
            assert outcome_item.rarity() == Rarity.RARE

    def test_apply_to_magic_item_returns_none(
        self, base_modifiers: list[ProcessedModifier]
    ) -> None:
        currency = Alchemy(1)
        item = Item()
        item.update_rarity(Rarity.MAGIC)
        wanted_mods: list[int] = []

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is None

    def test_apply_to_rare_item_returns_none(
        self, base_modifiers: list[ProcessedModifier]
    ) -> None:
        currency = Alchemy(1)
        item = Item()
        item.update_rarity(Rarity.RARE)
        wanted_mods: list[int] = []

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is None

    def test_apply_probabilities_sum_to_one(
        self, base_modifiers: list[ProcessedModifier]
    ) -> None:
        currency = Alchemy(1)
        item = Item()
        wanted_mods: list[int] = []

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        total_prob = sum(result.values())
        assert abs(total_prob - 1.0) < 1e-6

    def test_all_outcomes_have_multiple_mods(
        self, base_modifiers: list[ProcessedModifier]
    ) -> None:
        currency = Alchemy(1)
        item = Item()
        wanted_mods: list[int] = []

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        for outcome_item in result.keys():
            total_mods = len(outcome_item.get_prefix_modifiers()) + len(
                outcome_item.get_suffix_modifiers()
            )
            assert total_mods == 2

    def test_apply_with_empty_mods_returns_none(self) -> None:
        currency = Alchemy(1)
        item = Item()
        wanted_mods: list[int] = []
        base_modifiers: list[ProcessedModifier] = []

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is None


class TestAlchemyAdvanced:
    def test_respects_max_prefix_and_suffix_slots(self) -> None:
        currency = Alchemy(1)
        item = Item()
        wanted_mods: list[int] = []

        base_modifiers = [
            ProcessedModifier(
                modifier_name=f"Prefix{i}",
                affix="prefix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            )
            for i in range(5)
        ] + [
            ProcessedModifier(
                modifier_name=f"Suffix{i}",
                affix="suffix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            )
            for i in range(5)
        ]

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        for outcome_item in result.keys():
            assert len(outcome_item.get_prefix_modifiers()) <= item.max_prefix_slots
            assert len(outcome_item.get_suffix_modifiers()) <= item.max_suffix_slots

    def test_only_available_suffixes_rolled_when_no_prefixes(self) -> None:
        currency = Alchemy(1)
        item = Item()
        wanted_mods: list[int] = []

        base_modifiers = [
            ProcessedModifier(
                modifier_name=f"Suffix{i}",
                affix="suffix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            )
            for i in range(3)
        ]

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        assert len(result) == 1
        outcome_item = next(iter(result.keys()))
        assert len(outcome_item.get_prefix_modifiers()) == 0
        assert len(outcome_item.get_suffix_modifiers()) == 3
        assert abs(next(iter(result.values())) - 1.0) < 1e-6

    def test_item_with_2pre_2suff_slots_rolls_3_or_4_mods(self) -> None:
        currency = Alchemy(1)
        item = Item(max_prefix_slots=2, max_suffix_slots=2)
        wanted_mods: list[int] = []

        base_modifiers = [
            ProcessedModifier(
                modifier_name=f"Prefix{i}",
                affix="prefix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            )
            for i in range(3)
        ] + [
            ProcessedModifier(
                modifier_name=f"Suffix{i}",
                affix="suffix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            )
            for i in range(3)
        ]

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        for outcome_item in result.keys():
            total_mods = len(outcome_item.get_prefix_modifiers()) + len(
                outcome_item.get_suffix_modifiers()
            )
            assert total_mods in {3, 4}

    def test_single_available_prefix_rolled_100_percent(self) -> None:
        currency = Alchemy(1)
        item = Item(max_prefix_slots=2, max_suffix_slots=2)
        wanted_mods: list[int] = []

        # Only one prefix available
        base_modifiers = [
            ProcessedModifier(
                modifier_name="OnlyPrefix",
                affix="prefix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            )
        ] + [
            ProcessedModifier(
                modifier_name=f"Suffix{i}",
                affix="suffix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            )
            for i in range(10)
        ]

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        # Every outcome should have the one available prefix
        for outcome_item in result.keys():
            prefix_mods = outcome_item.get_prefix_modifiers()
            suffix_mods = outcome_item.get_suffix_modifiers()
            assert len(prefix_mods) == 1
            assert len(suffix_mods) == 2

    def test_mod_count_distribution_with_6_available_mods(self) -> None:
        currency = Alchemy(1)
        item = Item()
        wanted_mods: list[int] = []

        # 3 prefixes + 3 suffixes = 6 total (equals MAX_ITEM_MODIFIERS)
        base_modifiers = [
            ProcessedModifier(
                modifier_name=f"Prefix{i}",
                affix="prefix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            )
            for i in range(3)
        ] + [
            ProcessedModifier(
                modifier_name=f"Suffix{i}",
                affix="suffix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            )
            for i in range(3)
        ]

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        # Calculate probability distribution by mod count
        mod_count_probs = {4: 0.0, 5: 0.0, 6: 0.0}
        for outcome_item, prob in result.items():
            total_mods = len(outcome_item.get_prefix_modifiers()) + len(
                outcome_item.get_suffix_modifiers()
            )
            mod_count_probs[total_mods] += prob

        # Should match 4: 8/12, 5: 3/12, 6: 1/12
        assert abs(mod_count_probs[4] - 8 / 12) < 1e-6
        assert abs(mod_count_probs[5] - 3 / 12) < 1e-6
        assert abs(mod_count_probs[6] - 1 / 12) < 1e-6

    def test_mod_count_distribution_with_5_available_mods(self) -> None:
        currency = Alchemy(1)
        item = Item()
        wanted_mods: list[int] = []

        # 2 prefixes + 3 suffixes = 5 total
        base_modifiers = [
            ProcessedModifier(
                modifier_name=f"Prefix{i}",
                affix="prefix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            )
            for i in range(2)
        ] + [
            ProcessedModifier(
                modifier_name=f"Suffix{i}",
                affix="suffix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            )
            for i in range(3)
        ]

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        # Calculate probability distribution by mod count
        mod_count_probs = {4: 0.0, 5: 0.0}
        for outcome_item, prob in result.items():
            total_mods = len(outcome_item.get_prefix_modifiers()) + len(
                outcome_item.get_suffix_modifiers()
            )
            if total_mods in mod_count_probs:
                mod_count_probs[total_mods] += prob

        # Can't roll 6 mods, so 6 mod weight redistributes to 5 mods
        # Should be 4 mods: 8/12, 5 mods: 4/12 (3/12 + 1/12)
        assert abs(mod_count_probs[4] - 8 / 12) < 1e-6
        assert abs(mod_count_probs[5] - 4 / 12) < 1e-6

    def test_mod_count_distribution_with_4_available_mods(self) -> None:
        currency = Alchemy(1)
        item = Item()
        wanted_mods: list[int] = []

        # 3 prefixes + 1 suffix = 4 total
        base_modifiers = [
            ProcessedModifier(
                modifier_name=f"Prefix{i}",
                affix="prefix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            )
            for i in range(3)
        ] + [
            ProcessedModifier(
                modifier_name="Suffix0",
                affix="suffix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            )
        ]

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        # Calculate probability distribution by mod count
        mod_count_probs = {4: 0.0}
        for outcome_item, prob in result.items():
            total_mods = len(outcome_item.get_prefix_modifiers()) + len(
                outcome_item.get_suffix_modifiers()
            )
            if total_mods in mod_count_probs:
                mod_count_probs[total_mods] += prob

        # Can only roll 4 mods, so 100% should be 4 mods
        assert abs(mod_count_probs[4] - 1.0) < 1e-6

    def test_mod_count_distribution_with_4_slot_item(self) -> None:
        currency = Alchemy(1)
        item = Item(max_prefix_slots=2, max_suffix_slots=2)
        wanted_mods: list[int] = []

        # 2 prefixes + 2 suffixes = 4 total with item limited to 4 slots
        base_modifiers = [
            ProcessedModifier(
                modifier_name=f"Prefix{i}",
                affix="prefix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            )
            for i in range(2)
        ] + [
            ProcessedModifier(
                modifier_name=f"Suffix{i}",
                affix="suffix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            )
            for i in range(2)
        ]

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        # Calculate probability distribution by mod count
        mod_count_probs = {3: 0.0, 4: 0.0}
        for outcome_item, prob in result.items():
            total_mods = len(outcome_item.get_prefix_modifiers()) + len(
                outcome_item.get_suffix_modifiers()
            )
            if total_mods in mod_count_probs:
                mod_count_probs[total_mods] += prob

        # Item with max 4 slots uses 3-4 distribution: 50% 3 mods, 50% 4 mods
        assert abs(mod_count_probs[3] - 0.5) < 1e-6
        assert abs(mod_count_probs[4] - 0.5) < 1e-6

    def test_equal_weight_combinations_have_equal_probability(self) -> None:
        currency = Alchemy(1)
        item = Item(max_prefix_slots=2, max_suffix_slots=2)
        wanted_mods: list[int] = []

        # 2 prefixes (weight 100 each), 2 suffixes (weight 100 each)
        # Item has 4 total slots, so it will roll 3 or 4 mods (50/50)
        base_modifiers = [
            ProcessedModifier(
                modifier_name="Prefix0",
                affix="prefix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            ),
            ProcessedModifier(
                modifier_name="Prefix1",
                affix="prefix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            ),
            ProcessedModifier(
                modifier_name="Suffix0",
                affix="suffix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            ),
            ProcessedModifier(
                modifier_name="Suffix1",
                affix="suffix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            ),
        ]

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        # With equal weights, check that each specific mod appears equally often
        p0_freq = sum(
            prob
            for item_outcome, prob in result.items()
            if 0 in item_outcome.get_prefix_modifiers()
        )
        p1_freq = sum(
            prob
            for item_outcome, prob in result.items()
            if 1 in item_outcome.get_prefix_modifiers()
        )
        s0_freq = sum(
            prob
            for item_outcome, prob in result.items()
            if 2 in item_outcome.get_suffix_modifiers()
        )
        s1_freq = sum(
            prob
            for item_outcome, prob in result.items()
            if 3 in item_outcome.get_suffix_modifiers()
        )

        # All mods should appear equally often (equal weights)
        assert abs(p0_freq - p1_freq) < 1e-6
        assert abs(s0_freq - s1_freq) < 1e-6

    def test_unequal_weights_affect_probability(self) -> None:
        currency = Alchemy(1)
        item = Item(max_prefix_slots=2, max_suffix_slots=2)
        wanted_mods: list[int] = []

        # 2 prefixes (P0=200, P1=100), 2 suffixes (S0=150, S1=50)
        base_modifiers = [
            ProcessedModifier(
                modifier_name="Prefix0",
                affix="prefix",
                weight=200,
                tier=1,
                values="1-10",
                mtypes=["test"],
            ),
            ProcessedModifier(
                modifier_name="Prefix1",
                affix="prefix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            ),
            ProcessedModifier(
                modifier_name="Suffix0",
                affix="suffix",
                weight=150,
                tier=1,
                values="1-10",
                mtypes=["test"],
            ),
            ProcessedModifier(
                modifier_name="Suffix1",
                affix="suffix",
                weight=50,
                tier=1,
                values="1-10",
                mtypes=["test"],
            ),
        ]

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None

        # Calculate how often each mod appears
        p0_freq = sum(
            prob
            for item_outcome, prob in result.items()
            if 0 in item_outcome.get_prefix_modifiers()
        )
        p1_freq = sum(
            prob
            for item_outcome, prob in result.items()
            if 1 in item_outcome.get_prefix_modifiers()
        )
        s0_freq = sum(
            prob
            for item_outcome, prob in result.items()
            if 2 in item_outcome.get_suffix_modifiers()
        )
        s1_freq = sum(
            prob
            for item_outcome, prob in result.items()
            if 3 in item_outcome.get_suffix_modifiers()
        )

        # P0 should appear more often than P1 (weight 200 vs 100)
        # Due to sequential rolling, exact 2:1 ratio is not achieved
        assert p0_freq > p1_freq
        assert p0_freq / p1_freq > 1.05  # At least 5% more

        # S0 should appear more often than S1 (weight 150 vs 50)
        # Weight 150 vs 50 = 3:1 ratio, but sequential rolling dilutes this
        assert s0_freq > s1_freq
        assert s0_freq / s1_freq > 1.2  # Noticeably more

    def test_two_mods_manual_calculation(self) -> None:
        currency = Alchemy(1)
        item = Item(max_prefix_slots=2, max_suffix_slots=2)
        wanted_mods: list[int] = []

        # 1 prefix (weight 100), 1 suffix (weight 100)
        # Item will try to roll 3-4 mods but only 2 are available
        base_modifiers = [
            ProcessedModifier(
                modifier_name="Prefix0",
                affix="prefix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            ),
            ProcessedModifier(
                modifier_name="Suffix0",
                affix="suffix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            ),
        ]

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        # Should have single outcome with both mods, probability 1.0
        assert len(result) == 1
        assert abs(next(iter(result.values())) - 1.0) < 1e-6

    def test_three_mods_equal_weights(self) -> None:
        currency = Alchemy(1)
        item = Item(max_prefix_slots=2, max_suffix_slots=1)
        wanted_mods: list[int] = []

        # 2 prefixes (weight 100 each), 1 suffix (weight 100)
        base_modifiers = [
            ProcessedModifier(
                modifier_name="Prefix0",
                affix="prefix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            ),
            ProcessedModifier(
                modifier_name="Prefix1",
                affix="prefix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            ),
            ProcessedModifier(
                modifier_name="Suffix0",
                affix="suffix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            ),
        ]

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        # Should have single outcome with probability 1.0
        assert len(result) == 1
        assert abs(next(iter(result.values())) - 1.0) < 1e-6

    def test_specific_combination_probability(self) -> None:
        currency = Alchemy(1)
        item = Item(max_prefix_slots=2, max_suffix_slots=2)
        wanted_mods: list[int] = []

        # 2 prefixes (both weight 100), 2 suffixes (both weight 100)
        # Item will roll 3-4 mods
        base_modifiers = [
            ProcessedModifier(
                modifier_name="Prefix0",
                affix="prefix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            ),
            ProcessedModifier(
                modifier_name="Prefix1",
                affix="prefix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            ),
            ProcessedModifier(
                modifier_name="Suffix0",
                affix="suffix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            ),
            ProcessedModifier(
                modifier_name="Suffix1",
                affix="suffix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            ),
        ]

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        # With equal weights and 4 mods available:
        # 3 mods (50% chance): 4 combos possible (2P+1S or 1P+2S)
        # 4 mods (50% chance): 1 combo (all 4 mods)
        # Verify probabilities sum to 1.0
        assert abs(sum(result.values()) - 1.0) < 1e-6

        # The all-4-mods outcome should have probability 0.5
        all_four_prob = sum(
            prob
            for item_outcome, prob in result.items()
            if len(item_outcome.get_prefix_modifiers()) == 2
            and len(item_outcome.get_suffix_modifiers()) == 2
        )
        assert abs(all_four_prob - 0.5) < 1e-6

    def test_aggregate_mod_selection_frequencies(self) -> None:
        currency = Alchemy(1)
        item = Item()
        wanted_mods: list[int] = []

        # 3 prefixes (P0=100, P1=200, P2=300), 3 suffixes (all 100)
        base_modifiers = [
            ProcessedModifier(
                modifier_name="Prefix0",
                affix="prefix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            ),
            ProcessedModifier(
                modifier_name="Prefix1",
                affix="prefix",
                weight=200,
                tier=1,
                values="1-10",
                mtypes=["test"],
            ),
            ProcessedModifier(
                modifier_name="Prefix2",
                affix="prefix",
                weight=300,
                tier=1,
                values="1-10",
                mtypes=["test"],
            ),
            ProcessedModifier(
                modifier_name="Suffix0",
                affix="suffix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            ),
            ProcessedModifier(
                modifier_name="Suffix1",
                affix="suffix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            ),
            ProcessedModifier(
                modifier_name="Suffix2",
                affix="suffix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            ),
        ]

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None

        # Calculate aggregate frequencies
        p0_freq = sum(
            prob
            for item_outcome, prob in result.items()
            if 0 in item_outcome.get_prefix_modifiers()
        )
        p1_freq = sum(
            prob
            for item_outcome, prob in result.items()
            if 1 in item_outcome.get_prefix_modifiers()
        )
        p2_freq = sum(
            prob
            for item_outcome, prob in result.items()
            if 2 in item_outcome.get_prefix_modifiers()
        )
        s0_freq = sum(
            prob
            for item_outcome, prob in result.items()
            if 3 in item_outcome.get_suffix_modifiers()
        )
        s1_freq = sum(
            prob
            for item_outcome, prob in result.items()
            if 4 in item_outcome.get_suffix_modifiers()
        )
        s2_freq = sum(
            prob
            for item_outcome, prob in result.items()
            if 5 in item_outcome.get_suffix_modifiers()
        )

        # P1 should appear more often than P0 (weight 200 vs 100)
        assert p1_freq > p0_freq

        # P2 should appear most often (weight 300)
        assert p2_freq > p1_freq > p0_freq

        # All suffixes should appear roughly equally often (equal weights)
        # Allow some variance due to complex interactions
        assert abs(s0_freq - s1_freq) < 0.1
        assert abs(s1_freq - s2_freq) < 0.1
        assert abs(s0_freq - s2_freq) < 0.1

    def test_no_duplicate_items_in_results(self) -> None:
        currency = Alchemy(1)
        item = Item()
        wanted_mods: list[int] = []

        # Setup with multiple mods
        base_modifiers = [
            ProcessedModifier(
                modifier_name=f"Prefix{i}",
                affix="prefix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            )
            for i in range(3)
        ] + [
            ProcessedModifier(
                modifier_name=f"Suffix{i}",
                affix="suffix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            )
            for i in range(3)
        ]

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        # Verify all items in the result are unique by checking dict keys
        # If there were duplicates, they would overwrite each other
        items_list = list(result.keys())
        # Check that each item is truly unique by comparing their mod lists
        for i, item1 in enumerate(items_list):
            for item2 in items_list[i + 1 :]:
                # Items should be different (either different prefixes or suffixes)
                assert (
                    item1.get_prefix_modifiers() != item2.get_prefix_modifiers()
                    or item1.get_suffix_modifiers() != item2.get_suffix_modifiers()
                )


class TestExalt:
    def test_get_name(self) -> None:
        currency = Exalt(1)
        assert currency.get_name() == "exalt"

    def test_get_cost(self) -> None:
        currency = Exalt(50)
        assert currency.get_cost() == 50

    def test_get_cost_float(self) -> None:
        currency = Exalt(50.5)
        assert currency.get_cost() == 50.5

    def test_apply_to_rare_item_adds_one_mod(
        self, base_modifiers: list[ProcessedModifier]
    ) -> None:
        """Test exalt adds exactly one modifier to a rare item."""
        currency = Exalt(1)
        item = Item()
        item.update_rarity(Rarity.RARE)
        item.add_prefix(0)
        wanted_mods: list[int] = []

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        assert len(result) > 0
        for outcome_item in result.keys():
            assert outcome_item.rarity() == Rarity.RARE
            total_mods = len(outcome_item.get_prefix_modifiers()) + len(
                outcome_item.get_suffix_modifiers()
            )
            assert total_mods == 2  # Started with 1, should have 2 now

    def test_apply_to_normal_item_returns_none(
        self, base_modifiers: list[ProcessedModifier]
    ) -> None:
        """Exalt should only work on rare items."""
        currency = Exalt(1)
        item = Item()
        wanted_mods: list[int] = []

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is None

    def test_apply_to_magic_item_returns_none(
        self, base_modifiers: list[ProcessedModifier]
    ) -> None:
        """Exalt should only work on rare items."""
        currency = Exalt(1)
        item = Item()
        item.update_rarity(Rarity.MAGIC)
        item.add_prefix(0)
        wanted_mods: list[int] = []

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is None

    def test_apply_to_full_item_returns_none(
        self, base_modifiers: list[ProcessedModifier]
    ) -> None:
        """Exalt should return None when item already has max mods."""
        currency = Exalt(1)
        item = Item()
        item.update_rarity(Rarity.RARE)
        # Fill all slots
        item.add_prefix(0)
        item.add_prefix(0)
        item.add_prefix(0)
        item.add_suffix(1)
        item.add_suffix(1)
        item.add_suffix(1)
        wanted_mods: list[int] = []

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is None

    def test_apply_probabilities_sum_correctly(
        self, base_modifiers: list[ProcessedModifier]
    ) -> None:
        """Test probabilities sum correctly when both prefix and suffix are possible."""
        currency = Exalt(1)
        item = Item()
        item.update_rarity(Rarity.RARE)
        item.add_prefix(0)
        wanted_mods: list[int] = []

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        total_prob = sum(result.values())
        # Should sum to 1.0 because we can only roll the suffix
        # (prefix mod 0 is already on the item, so we can't roll it again)
        assert abs(total_prob - 1.0) < 1e-6

    def test_50_50_prefix_suffix_split(self) -> None:
        """Test 50/50 split between prefix and suffix when both are available."""
        currency = Exalt(1)
        item = Item()
        item.update_rarity(Rarity.RARE)
        item.add_prefix(0)
        wanted_mods: list[int] = []

        # Create multiple prefixes and suffixes to choose from
        base_modifiers = [
            ProcessedModifier(
                modifier_name=f"Prefix{i}",
                affix="prefix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            )
            for i in range(3)
        ] + [
            ProcessedModifier(
                modifier_name=f"Suffix{i}",
                affix="suffix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            )
            for i in range(3)
        ]

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        prefix_prob = 0.0
        suffix_prob = 0.0
        for outcome_item, prob in result.items():
            prefix_mods = outcome_item.get_prefix_modifiers()
            suffix_mods = outcome_item.get_suffix_modifiers()
            # We started with 1 prefix
            if len(prefix_mods) == 2:  # Added a prefix
                prefix_prob += prob
            if len(suffix_mods) == 1:  # Added a suffix
                suffix_prob += prob

        # Should be 50/50
        assert abs(prefix_prob - 0.5) < 1e-6
        assert abs(suffix_prob - 0.5) < 1e-6

    def test_100_suffix_when_prefix_full(self) -> None:
        """Test 100% suffix when prefixes are maxed out."""
        currency = Exalt(1)
        item = Item()
        item.update_rarity(Rarity.RARE)
        # Fill all prefix slots
        item.add_prefix(0)
        item.add_prefix(1)
        item.add_prefix(2)
        wanted_mods: list[int] = []

        base_modifiers = [
            ProcessedModifier(
                modifier_name=f"Prefix{i}",
                affix="prefix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            )
            for i in range(4)
        ] + [
            ProcessedModifier(
                modifier_name=f"Suffix{i}",
                affix="suffix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            )
            for i in range(3)
        ]

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        # All outcomes should have added a suffix
        for outcome_item in result.keys():
            assert len(outcome_item.get_prefix_modifiers()) == 3
            assert len(outcome_item.get_suffix_modifiers()) == 1

    def test_100_prefix_when_suffix_full(self) -> None:
        """Test 100% prefix when suffixes are maxed out."""
        currency = Exalt(1)
        item = Item()
        item.update_rarity(Rarity.RARE)
        wanted_mods: list[int] = []

        base_modifiers = [
            ProcessedModifier(
                modifier_name=f"Prefix{i}",
                affix="prefix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            )
            for i in range(3)
        ] + [
            ProcessedModifier(
                modifier_name=f"Suffix{i}",
                affix="suffix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            )
            for i in range(4)
        ]

        # Fill all suffix slots (indices 3, 4, 5 are suffixes in base_modifiers)
        item.add_suffix(3)
        item.add_suffix(4)
        item.add_suffix(5)

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        # All outcomes should have added a prefix
        for outcome_item in result.keys():
            assert len(outcome_item.get_prefix_modifiers()) == 1
            assert len(outcome_item.get_suffix_modifiers()) == 3

    def test_doesnt_add_duplicate_modifiers(self) -> None:
        """Test exalt doesn't add modifiers that are already on the item."""
        currency = Exalt(1)
        item = Item()
        item.update_rarity(Rarity.RARE)
        item.add_prefix(0)  # Add first prefix
        wanted_mods: list[int] = []

        # Only one prefix available (same as what's already on the item)
        # and one suffix available
        base_modifiers = [
            ProcessedModifier(
                modifier_name="UniquePrefix",
                affix="prefix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            ),
            ProcessedModifier(
                modifier_name="UniqueSuffix",
                affix="suffix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            ),
        ]

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        # Should only add the suffix (can't add duplicate prefix)
        for outcome_item in result.keys():
            assert len(outcome_item.get_prefix_modifiers()) == 1
            assert len(outcome_item.get_suffix_modifiers()) == 1
        # Should have 100% probability of adding the suffix
        assert abs(sum(result.values()) - 1.0) < 1e-6

    def test_respects_weight_distribution(self) -> None:
        """Test that weights affect probability correctly."""
        currency = Exalt(1)
        item = Item()
        item.update_rarity(Rarity.RARE)
        wanted_mods: list[int] = []

        # Two suffixes with different weights
        base_modifiers = [
            ProcessedModifier(
                modifier_name="HeavySuffix",
                affix="suffix",
                weight=300,
                tier=1,
                values="1-10",
                mtypes=["test"],
            ),
            ProcessedModifier(
                modifier_name="LightSuffix",
                affix="suffix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            ),
        ]

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is not None
        # HeavySuffix should have 3x the probability of LightSuffix
        heavy_prob = sum(
            prob for outcome, prob in result.items() if 0 in outcome.get_suffix_modifiers()
        )
        light_prob = sum(
            prob for outcome, prob in result.items() if 1 in outcome.get_suffix_modifiers()
        )

        # Should be 300/(300+100) = 0.75 for heavy, 0.25 for light
        assert abs(heavy_prob - 0.75) < 1e-6
        assert abs(light_prob - 0.25) < 1e-6

    def test_returns_none_when_no_available_mods(self) -> None:
        """Test returns None when item is full or all mods are already on item."""
        currency = Exalt(1)
        item = Item()
        item.update_rarity(Rarity.RARE)
        item.add_prefix(0)
        item.add_suffix(1)
        wanted_mods: list[int] = []

        # Only the mods already on the item are available
        base_modifiers = [
            ProcessedModifier(
                modifier_name="Prefix0",
                affix="prefix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            ),
            ProcessedModifier(
                modifier_name="Suffix1",
                affix="suffix",
                weight=100,
                tier=1,
                values="1-10",
                mtypes=["test"],
            ),
        ]

        result = currency.apply(base_modifiers, wanted_mods, item)

        assert result is None
