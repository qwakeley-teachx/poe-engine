import os
import pytest

from poe_engine.craft import ModGroupStrategy
from poe_engine.currencies import (
    Augmentation,
    Exalt,
    Scour,
    Regal,
    Transmutation,
    Alteration,
)
from poe_engine.item import Item
from poe_engine import mdp
from poe_engine.mdp import (
    display_craft_paths,
    evaluate_policy_expectations,
    generate_optimal_policy,
    solve,
)
from poe_engine.parser import ProcessedModifier, get_mods

DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "data.json")


def strategy_for(
    wanted_mods: list[int],
    base_modifiers: list[ProcessedModifier],
    allow_extra_mods: bool = False,
) -> ModGroupStrategy:
    return ModGroupStrategy(
        [{m} for m in wanted_mods], base_modifiers, allow_extra_mods=allow_extra_mods
    )


def test_parse_mods():
    mods = get_mods("20", DATA_PATH)
    assert len(mods) > 0


def test_very_complex_alt_aug_regal_craft():
    base_modifiers = get_mods("20")

    def find_mod_index(name: str, tier: int) -> int:
        for idx, mod in enumerate(base_modifiers):
            if mod.modifier_name == name and mod.tier == tier:
                return idx
        raise AssertionError(f"Mod {name} tier {tier} not found")

    wanted_mods = [
        find_mod_index("Bow Attacks fire # additional Arrows", 2),
        find_mod_index("#% increased Physical Damage", 8),
        find_mod_index("+# to Level of Socketed Gems", 1),
    ]
    currencies = [
        Transmutation(1),
        Augmentation(1),
        Regal(1),
        Scour(1),
        Alteration(1),
        Exalt(1),
    ]
    start_item = Item()
    strategy = strategy_for(wanted_mods, base_modifiers)

    _, q = solve(
        start_item,
        currencies,
        base_modifiers,
        wanted_mods,
        strategy=strategy,
        epsilon=1e-4,
        max_iterations=10000,
    )
    policy = generate_optimal_policy(q, strategy)
    steps, cost = evaluate_policy_expectations(
        policy,
        currencies,
        base_modifiers,
        wanted_mods,
        strategy=strategy,
        start_item=start_item,
    )

    print(
        display_craft_paths(
            policy,
            currencies,
            base_modifiers,
            wanted_mods,
            strategy=strategy,
        )
    )
    print(steps, cost)

    assert 1 == 2
    # For complex real-world crafts, just verify the solver produces a valid result
    assert steps > 0
    assert cost > 0
    # Note: steps != cost because alteration costs 0.5 per use


def test_simple_high_probability_craft():
    """Small mod set with known expectation (1.5 actions on average)."""
    base_modifiers = [
        ProcessedModifier(
            modifier_name="Target Prefix",
            affix="prefix",
            weight=1,
            tier=1,
            values="",
            mtypes=[],
        ),
        ProcessedModifier(
            modifier_name="Target Suffix",
            affix="suffix",
            weight=1,
            tier=1,
            values="",
            mtypes=[],
        ),
    ]

    wanted_mods = [0, 1]
    currencies = [Transmutation(1), Augmentation(1)]
    start_item = Item()
    strategy = strategy_for(wanted_mods, base_modifiers)

    # With equal weights and these two currencies:
    # - Transmutation outcomes: 50% both (done in 1 step),
    #   25% prefix-only, 25% suffix-only.
    # - Augmentation fills the missing affix with certainty.
    # Expected steps = 0.5*1 + 0.25*2 + 0.25*2 = 1.5
    _, q = solve(
        start_item,
        currencies,
        base_modifiers,
        wanted_mods,
        strategy=strategy,
        epsilon=1e-6,
        max_iterations=200,
    )
    policy = generate_optimal_policy(q, strategy)
    steps, cost = evaluate_policy_expectations(
        policy,
        currencies,
        base_modifiers,
        wanted_mods,
        strategy=strategy,
        start_item=start_item,
    )

    assert steps == pytest.approx(1.5, rel=1e-6)
    assert cost == pytest.approx(1.5, rel=1e-6)


def test_trans_regal_two_prefixes_expected_cost():
    """Use real currencies (transmutation/regal/scour) with hand-calculable expectation."""
    # Mod set: two target prefixes (equal weight) and one decoy suffix.
    base_modifiers = [
        ProcessedModifier(
            modifier_name="Target A",
            affix="prefix",
            weight=1,
            tier=1,
            values="",
            mtypes=[],
        ),
        ProcessedModifier(
            modifier_name="Target B",
            affix="prefix",
            weight=1,
            tier=1,
            values="",
            mtypes=[],
        ),
        ProcessedModifier(
            modifier_name="Decoy Suffix",
            affix="suffix",
            weight=1,
            tier=1,
            values="",
            mtypes=[],
        ),
    ]
    wanted_mods = [0, 1]

    trans = Transmutation(1)
    regal = Regal(1)
    scour = Scour(1)
    currencies = [trans, regal, scour]
    strategy = strategy_for(wanted_mods, base_modifiers)

    # Hand math:
    # Trans outcomes from normal:
    #   - Prefix only (25%): hits A or B (0.5 each). Regal then succeeds 50% (adds the other prefix) or fails 50%.
    #   - Prefix+suffix (50%): hits A or B (0.5 each). Regal succeeds 50% or fails 50%.
    #   - Suffix only (25%): success impossible; optimal to scour immediately (cost 1) instead of wasting a regal.
    #
    # Success probability per cycle p = 0.125 (prefix-only success) + 0.25 (prefix+suffix success) = 0.375.
    # Expected cost per cycle:
    #   success branches: 0.375 * 2 (trans+regal) = 0.75
    #   prefix-only fail: 0.125 * 3 (trans+regal+scour) = 0.375
    #   prefix+suffix fail: 0.25 * 3 = 0.75
    #   suffix-only reset: 0.25 * 2 (trans+scour) = 0.5
    #   total = 2.375
    # Expected total cost to success = cost_per_cycle / p = 2.375 / 0.375 = 6.333...
    expected_cost = 2.375 / 0.375

    _, q = solve(
        Item(),
        currencies,
        base_modifiers,
        wanted_mods,
        strategy=strategy,
        epsilon=1e-6,
        max_iterations=5000,
    )
    policy = generate_optimal_policy(q, strategy)
    steps, cost = evaluate_policy_expectations(
        policy,
        currencies,
        base_modifiers,
        wanted_mods,
        strategy=strategy,
        start_item=Item(),
    )

    assert steps == pytest.approx(cost, rel=1e-9)
    assert steps == pytest.approx(expected_cost, rel=1e-6)
