from typing import TYPE_CHECKING

from poe_engine.constants import Rarity
from poe_engine.craft import ModGroupStrategy
from poe_engine.currencies import Augmentation, Scour, Regal, Transmutation
from poe_engine.item import Item
from poe_engine.mdp import (
    display_policy,
    evaluate_policy_expectations,
    generate_optimal_policy,
    solve,
)
from poe_engine.parser import ProcessedModifier

if TYPE_CHECKING:
    from poe_engine.currencies import Currency


def test_mod_strategy_prunes_extras_and_reaches_terminal() -> None:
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
            modifier_name="Decoy Prefix",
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
        ProcessedModifier(
            modifier_name="Decoy Suffix",
            affix="suffix",
            weight=1,
            tier=1,
            values="",
            mtypes=[],
        ),
    ]

    # Transmute splits: 12.5% both targets (cost 1, success); 25% single target (cost 1 then augment); 62.5% decoy present (cost 1 then scour).
    # Prefix-only path: 0.125 to reach, augment hits 0.5 -> success at cost 2; misses 0.5 -> cost 3 then reset. Suffix-only is symmetric.
    # Any decoy path: 0.625 to reach, cost 2, then reset.
    # Expected cost per cycle = 0.125*1 + 0.125*(0.5*2 + 0.5*3) + 0.125*(0.5*2 + 0.5*3) + 0.625*2 = 2.0.
    # Success probability per cycle = 0.125 (both) + 0.125*0.5 (prefix->aug) + 0.125*0.5 (suffix->aug) = 0.25.
    # Expected cost to first success = 2.0 / 0.25 = 8.0.
    wanted_mods = [0, 2]
    strategy = ModGroupStrategy([{0}, {2}], base_modifiers, allow_extra_mods=False)
    currencies: list[Currency] = [Transmutation(1), Augmentation(1), Scour(1)]
    start_item = Item()

    v, q = solve(
        start_item,
        currencies,
        base_modifiers,
        wanted_mods,
        strategy=strategy,
        epsilon=1e-6,
        max_iterations=1000,
    )
    policy = generate_optimal_policy(q, strategy)

    print("\n" + display_policy(policy, base_modifiers, strategy))

    steps, cost = evaluate_policy_expectations(
        policy,
        currencies,
        base_modifiers,
        wanted_mods,
        strategy=strategy,
        start_item=start_item,
    )

    print(f"\nExpected steps: {steps:.2f}")
    print(f"Expected cost: {cost:.2f}")

    states = set(v.keys()) | {state for state, _ in q.keys()}
    assert states, "Expected solve to explore at least one state"
    assert any(strategy.is_terminal(s) for s in states)
    # Napkin math for this scenario (pruning extras / renormalizing): 25% success per trial,
    # expected cost/steps per trial 2.0, so cost/steps to success = 2 / 0.25 = 8.
    assert abs(cost - 8.0) < 1e-4 * 8.0


def test_regal_used_only_when_ready_for_rare_targets() -> None:
    base_modifiers = [
        ProcessedModifier(
            modifier_name="Target Prefix A",
            affix="prefix",
            weight=100,
            tier=1,
            values="",
            mtypes=[],
        ),
        ProcessedModifier(
            modifier_name="Target Prefix B",
            affix="prefix",
            weight=1,
            tier=1,
            values="",
            mtypes=[],
        ),
        ProcessedModifier(
            modifier_name="Decoy Prefix",
            affix="prefix",
            weight=100,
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
        ProcessedModifier(
            modifier_name="Decoy Suffix A",
            affix="suffix",
            weight=1,
            tier=1,
            values="",
            mtypes=[],
        ),
        ProcessedModifier(
            modifier_name="Decoy Suffix B",
            affix="suffix",
            weight=1,
            tier=1,
            values="",
            mtypes=[],
        ),
    ]

    wanted_mods = [0, 1, 3]
    strategy = ModGroupStrategy([{0}, {1}, {3}], base_modifiers, allow_extra_mods=False)
    currencies: list[Currency] = [
        Transmutation(1),
        Augmentation(1),
        Regal(100),
        Scour(1),
    ]
    start_item = Item()

    v, q = solve(
        start_item,
        currencies,
        base_modifiers,
        wanted_mods,
        strategy=strategy,
        epsilon=1e-6,
        max_iterations=5000,
    )
    policy = generate_optimal_policy(q, strategy)

    print("\n" + display_policy(policy, base_modifiers, strategy))

    steps, cost = evaluate_policy_expectations(
        policy,
        currencies,
        base_modifiers,
        wanted_mods,
        strategy=strategy,
        start_item=start_item,
    )

    print(f"\nExpected steps: {steps:.2f}")
    print(f"Expected cost: {cost:.2f}")

    def make_state(prefix_indices: list[int], suffix_indices: list[int]) -> Item:
        item = Item()
        for idx in prefix_indices:
            item.add_prefix(idx)
        for idx in suffix_indices:
            item.add_suffix(idx)
        item.update_rarity(Rarity.MAGIC)
        return strategy.make_generic(item)

    state_prefix_a_suffix = make_state([0], [3])
    state_prefix_b_suffix = make_state([1], [3])
    state_prefix_only = make_state([0], [])

    # The optimal policy should regal from [B, Suffix] (good odds: 25% success)
    # but restart from [A, Suffix] (terrible odds: 0.5% success)
    # Since we MUST regal to reach terminal (need 3 mods = rare), policy must use it somewhere!
    assert policy[state_prefix_a_suffix] == "scour", (
        "Should restart from [A, Suffix] (bad odds)"
    )
    assert policy[state_prefix_b_suffix] == "regal", (
        "Should regal from [B, Suffix] (only way to finish)"
    )
