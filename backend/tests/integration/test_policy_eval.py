import pytest
from poe_engine.craft import ModGroupStrategy
from poe_engine.currencies import Currency
from poe_engine.item import Item
from poe_engine.mdp import evaluate_policy_expectations, generate_optimal_policy, solve
from poe_engine.parser import ProcessedModifier


class SimpleCurrency(Currency):
    """Currency with a known success probability to validate expectations."""

    def __init__(self, name: str, success_prob: float, cost: float = 1.0) -> None:
        self._name = name
        self._success_prob = success_prob
        self._cost = cost

    def get_name(self) -> str:
        return self._name

    def get_cost(self) -> float:
        return self._cost

    def apply(
        self,
        base_modifiers: list[ProcessedModifier],
        wanted_modifiers: list[int],
        item: Item,
    ) -> dict[Item, float] | None:
        # Terminal state already reached; no further transitions.
        if wanted_modifiers and wanted_modifiers[0] in item.get_prefix_modifiers():
            return None

        terminal = item.clone()
        terminal.add_prefix(wanted_modifiers[0])

        stay = item.clone()

        return {terminal: self._success_prob, stay: 1.0 - self._success_prob}


def test_policy_expectation_matches_geometric() -> None:
    """Validate expected steps/cost against a geometric process."""
    success_prob = 0.2  # Expected steps for geometric(0.2) is 1 / 0.2 = 5
    currency = SimpleCurrency("simple", success_prob, cost=1.0)

    start_item = Item()
    wanted_mods = [0]
    strategy = ModGroupStrategy([{m} for m in wanted_mods], [])

    # Value iteration to produce a policy (there is only one action).
    v, q = solve(
        start_item,
        [currency],
        base_modifiers=[],
        wanted_mods=wanted_mods,
        strategy=strategy,
        epsilon=1e-5,
        max_iterations=100,
    )
    policy = generate_optimal_policy(q, strategy)

    steps, cost = evaluate_policy_expectations(
        policy, [currency], [], wanted_mods, strategy=strategy, start_item=start_item
    )

    # Allow a small tolerance for floating point error.
    assert steps == pytest.approx(5.0, rel=1e-6)
    assert cost == pytest.approx(5.0, rel=1e-6)
