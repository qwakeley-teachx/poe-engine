from collections import deque

from .constants import UNWANTED_MODIFIER
from .craft import CraftStrategy
from .currencies import Currency
from .item import Item
from .parser import ProcessedModifier

DEFAULT_EPSILON: float = 1e-3
GAMMA: float = 0.999
PROBABILITY_THRESHOLD: float = 1e-8


class MDPGraph:
    def __init__(self) -> None:
        super().__init__()
        self._edges: dict[tuple[Item, str], dict[Item, float]] = {}

    def get_transitions(
        self, state: Item, currency: Currency
    ) -> dict[Item, float] | None:
        return self._edges.get((state, currency.get_name()))

    def set_transitions(
        self, state: Item, currency: Currency, transitions: dict[Item, float]
    ) -> None:
        self._edges[(state, currency.get_name())] = transitions


def solve(
    start_item: Item,
    currencies: list[Currency],
    base_modifiers: list[ProcessedModifier],
    wanted_mods: list[int],
    strategy: CraftStrategy,
    *,
    epsilon: float = DEFAULT_EPSILON,
    max_iterations: int = 5000,
    debug: bool = False,
) -> tuple[dict[Item, float], dict[tuple[Item, str], float]]:
    # Phase 1: Discover all reachable states via BFS
    start_state = start_item.clone()
    queue: deque[Item] = deque([start_state])
    seen_states: set[Item] = {start_state}
    graph = MDPGraph()
    terminal_states: set[Item] = set()

    if debug:
        print("Phase 1: Discovering reachable states...")

    while queue:
        current_item = queue.popleft()

        if strategy.is_terminal(current_item):
            terminal_states.add(current_item)
            continue

        for currency in currencies:
            action = currency.get_name()

            if graph.get_transitions(current_item, currency) is not None:
                continue

            transit = currency.apply(base_modifiers, wanted_mods, current_item.clone())
            if transit is None:
                continue

            transitions = _process_transitions(transit, strategy)
            if transitions is None:
                continue

            graph.set_transitions(current_item, currency, transitions)

            for next_item in transitions.keys():
                if next_item not in seen_states:
                    seen_states.add(next_item)
                    queue.append(next_item)
                    if strategy.is_terminal(next_item):
                        terminal_states.add(next_item)

    if debug:
        print(
            f"  Discovered {len(seen_states)} states ({len(terminal_states)} terminal)"
        )

    # Phase 2: Policy Iteration (exact, no discounting needed)
    # Build list of non-terminal states
    non_terminal_states = [s for s in seen_states if s not in terminal_states]
    state_index = {s: i for i, s in enumerate(non_terminal_states)}
    n = len(non_terminal_states)

    # Get available actions for each state
    available_actions: dict[Item, list[Currency]] = {}
    for state in non_terminal_states:
        actions = []
        for currency in currencies:
            if graph.get_transitions(state, currency) is not None:
                actions.append(currency)
        available_actions[state] = actions

    # Initialize policy with any action, then fix cycles
    policy: dict[Item, Currency] = {}
    for state in non_terminal_states:
        if available_actions[state]:
            policy[state] = available_actions[state][0]

    # Iteratively fix: find states that can't reach terminal under policy, try other actions
    def _states_reaching_terminal() -> set[Item]:
        """Backward BFS: which states can reach terminal under current policy?"""
        reaching: set[Item] = set(terminal_states)
        changed = True
        while changed:
            changed = False
            for state in non_terminal_states:
                if state in reaching:
                    continue
                currency = policy.get(state)
                if currency is None:
                    continue
                transitions = graph.get_transitions(state, currency)
                if transitions is None:
                    continue
                if any(next_s in reaching for next_s in transitions.keys()):
                    reaching.add(state)
                    changed = True
        return reaching

    # Fix cycles by trying alternative actions for stuck states
    for _ in range(len(currencies)):  # Max iterations = number of currencies
        reaching = _states_reaching_terminal()
        stuck_states = [s for s in non_terminal_states if s not in reaching]
        if not stuck_states:
            break

        # For each stuck state, try a different action
        improved = False
        for state in stuck_states:
            current_action = policy.get(state)
            for alt_action in available_actions[state]:
                if alt_action == current_action:
                    continue
                # Temporarily try this action
                policy[state] = alt_action
                # Check if it helps (leads to a state that can reach terminal)
                transitions = graph.get_transitions(state, alt_action)
                if transitions and any(
                    next_s in reaching or next_s in terminal_states
                    for next_s in transitions.keys()
                ):
                    improved = True
                    break
            else:
                # No better action found, restore original
                if current_action:
                    policy[state] = current_action

        if not improved:
            break

    if debug:
        print("Phase 2: Policy iteration...")

    q: dict[tuple[Item, str], float] = {}
    v: dict[Item, float] = {s: 0.0 for s in terminal_states}

    for iteration in range(max_iterations):
        # Policy Evaluation: Solve (I - P) * V = c for current policy
        # V[s] = cost[s] + sum_s' P(s'|s, policy[s]) * V[s']
        # (I - P) * V = c
        A = [[0.0] * n for _ in range(n)]
        b = [0.0] * n

        for state in non_terminal_states:
            i = state_index[state]
            A[i][i] = 1.0  # I term

            currency = policy.get(state)
            if currency is None:
                continue

            b[i] = currency.get_cost()  # cost (positive, we minimize)
            transitions = graph.get_transitions(state, currency)
            if transitions is None:
                continue

            for next_state, prob in transitions.items():
                if next_state in terminal_states:
                    # Terminal states have V=0, no contribution
                    pass
                elif next_state in state_index:
                    j = state_index[next_state]
                    A[i][j] -= prob  # -P term

        # Solve the linear system
        try:
            v_list = _solve_linear_system(A, b)
            for state in non_terminal_states:
                v[state] = v_list[state_index[state]]
        except RuntimeError:
            if debug:
                print(
                    f"  Singular matrix at iteration {iteration}, using current values"
                )
            break

        # Policy Improvement: For each state, find the action that minimizes cost
        policy_stable = True
        for state in non_terminal_states:
            best_action = policy.get(state)
            best_q = float("inf")

            for currency in available_actions[state]:
                action = currency.get_name()
                cost = currency.get_cost()
                q_value = cost

                transitions = graph.get_transitions(state, currency)
                if transitions:
                    for next_state, prob in transitions.items():
                        next_v = v.get(next_state, 0.0)
                        q_value += prob * next_v

                q[(state, action)] = -q_value  # Store as negative for compatibility

                if q_value < best_q:
                    best_q = q_value
                    best_action = currency

            if best_action != policy.get(state):
                policy_stable = False
                policy[state] = best_action

        if debug:
            print(f"  Iteration {iteration}: policy_stable={policy_stable}")

        if policy_stable:
            if debug:
                print(f"  Converged after {iteration + 1} iterations")
            break

    # Convert v to negative (for compatibility with existing code that expects negative costs)
    v_neg: dict[Item, float] = {}
    for state, val in v.items():
        v_neg[state] = -val

    return v_neg, q


def _process_transitions(
    transitions: dict[Item, float],
    strategy: CraftStrategy,
) -> dict[Item, float] | None:
    """Make generic and prune transition targets, renormalizing probabilities."""
    processed: dict[Item, float] = {}
    for item, prob in transitions.items():
        next_item = strategy.make_generic(item.clone())
        processed[next_item] = processed.get(next_item, 0.0) + prob

    total = sum(processed.values())
    if total <= 0.0:
        return None
    if abs(total - 1.0) > PROBABILITY_THRESHOLD:
        raise RuntimeError(f"Transition probabilities do not sum to 1.0: {total}")
    for item in list(processed.keys()):
        processed[item] /= total
    return processed


def _solve_linear_system(a: list[list[float]], b: list[float]) -> list[float]:
    """Simple Gaussian elimination with partial pivoting."""
    n = len(a)
    for i in range(n):
        pivot = max(range(i, n), key=lambda r: abs(a[r][i]))
        if abs(a[pivot][i]) < 1e-12:
            raise RuntimeError("Singular matrix encountered in policy evaluation")
        if pivot != i:
            a[i], a[pivot] = a[pivot], a[i]
            b[i], b[pivot] = b[pivot], b[i]
        pivot_val = a[i][i]
        for j in range(i, n):
            a[i][j] /= pivot_val
        b[i] /= pivot_val
        for r in range(i + 1, n):
            factor = a[r][i]
            if factor == 0.0:
                continue
            for c in range(i, n):
                a[r][c] -= factor * a[i][c]
            b[r] -= factor * b[i]

    # Back substitution
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = b[i] - sum(a[i][j] * x[j] for j in range(i + 1, n))
    return x


def evaluate_policy_expectations(
    policy: dict[Item, str],
    currencies: list[Currency],
    base_modifiers: list[ProcessedModifier],
    wanted_mods: list[int],
    strategy: CraftStrategy,
    start_item: Item | None = None,
) -> tuple[float, float]:
    """Compute expected steps and currency cost to reach terminal under a fixed policy.

    Builds the absorbing Markov chain for the policy and solves (I - P)^{-1} * b,
    once with b=1 (steps) and once with b=action_cost (cost).
    """
    start = strategy.make_generic(start_item.clone() if start_item else Item())

    currency_by_name = {c.get_name(): c for c in currencies}

    states: list[Item] = []
    state_index: dict[Item, int] = {}
    queue: deque[Item] = deque([start])

    # Discover all reachable states under the policy
    while queue:
        s = queue.popleft()
        if s in state_index:
            continue
        idx = len(states)
        states.append(s)
        state_index[s] = idx

        action_name = policy.get(s)
        cur = currency_by_name.get(action_name) if action_name else None
        if cur is None:
            continue

        transitions_raw = cur.apply(base_modifiers, wanted_mods, s.clone())
        if transitions_raw is None:
            continue
        transitions = _process_transitions(transitions_raw, strategy)
        if transitions is None:
            continue
        for nxt in transitions.keys():
            queue.append(nxt)

    n = len(states)
    # Expected steps: b_steps = 1 per action
    A_steps = [[0.0 for _ in range(n)] for _ in range(n)]
    b_steps = [1.0 for _ in range(n)]
    # Expected currency cost: b_cost = cost per action
    A_cost = [[0.0 for _ in range(n)] for _ in range(n)]
    b_cost = [0.0 for _ in range(n)]

    for state, idx in state_index.items():
        if strategy.is_terminal(state):
            A_steps[idx][idx] = 1.0
            b_steps[idx] = 0.0
            A_cost[idx][idx] = 1.0
            b_cost[idx] = 0.0
            continue

        action_name = policy.get(state)
        cur = currency_by_name.get(action_name) if action_name else None
        transitions = None
        if cur is not None:
            transitions_raw = cur.apply(base_modifiers, wanted_mods, state.clone())
            if transitions_raw is not None:
                transitions = _process_transitions(transitions_raw, strategy)

        if cur is None or transitions is None:
            # Absorbing dead-end: zero additional steps/cost
            A_steps[idx][idx] = 1.0
            b_steps[idx] = 0.0
            A_cost[idx][idx] = 1.0
            b_cost[idx] = 0.0
            continue

        A_steps[idx][idx] = 1.0
        A_cost[idx][idx] = 1.0
        b_cost[idx] = cur.get_cost()

        for nxt, prob in transitions.items():
            nxt_idx = state_index[nxt]
            A_steps[idx][nxt_idx] -= prob
            A_cost[idx][nxt_idx] -= prob

    steps = _solve_linear_system(A_steps, b_steps)
    cost = _solve_linear_system(A_cost, b_cost)
    start_idx = state_index[start]
    return steps[start_idx], cost[start_idx]


def count_mods(item: Item, wanted_mods: list[int]) -> int:
    count = 0
    for m in item.get_prefix_modifiers():
        if m in wanted_mods:
            count += 1

    for m in item.get_suffix_modifiers():
        if m in wanted_mods:
            count += 1

    return count


def generate_optimal_policy(
    q: dict[tuple[Item, str], float],
    strategy: CraftStrategy,
) -> dict[Item, str]:
    policy: dict[Item, str] = {}
    state_q_values: dict[Item, tuple[str, float]] = {}

    for (state, action), q_value in q.items():
        if state in state_q_values:
            best_action, best_q = state_q_values[state]
            if q_value > best_q:
                state_q_values[state] = (action, q_value)
        else:
            state_q_values[state] = (action, q_value)

    for state, (best_action, _) in state_q_values.items():
        policy[state] = best_action

    return policy


def display_craft_paths(
    policy: dict[Item, str],
    currencies: list[Currency],
    base_modifiers: list[ProcessedModifier],
    wanted_mods: list[int],
    strategy: CraftStrategy,
    start_item: Item | None = None,
    max_paths: int | None = None,
    min_probability: float = 0.0,
    max_depth: int = 50,
) -> str:
    """Display policy state-action mappings reachable from start state.

    Args:
        policy: The crafting policy to follow
        currencies: Available currencies
        base_modifiers: All possible modifiers
        wanted_mods: Target modifier indices
        strategy: Crafting strategy
        start_item: Starting item (defaults to empty Item)
        max_paths: Unused (kept for compatibility)
        min_probability: Unused (kept for compatibility)
        max_depth: Maximum depth to explore from start state

    Returns:
        Formatted string showing state-action-transitions
    """
    if start_item is None:
        start_item = Item()

    start_state = strategy.make_generic(start_item.clone())
    currency_by_name = {c.get_name(): c for c in currencies}

    def _get_mod_name(idx: int) -> str:
        if idx == UNWANTED_MODIFIER:
            return "Unwanted Mod"
        elif idx < len(base_modifiers):
            return base_modifiers[idx].modifier_name
        else:
            return f"Mod_{idx}"

    def _format_item(item: Item) -> str:
        prefix_names = [_get_mod_name(idx) for idx in item.get_prefix_modifiers()]
        suffix_names = [_get_mod_name(idx) for idx in item.get_suffix_modifiers()]
        all_mods = prefix_names + suffix_names
        return f"[{', '.join(all_mods)}]" if all_mods else "[]"

    # BFS to discover reachable states
    visited: set[Item] = set()
    queue: deque[tuple[Item, int]] = deque([(start_state, 0)])
    state_info: list[tuple[Item, str, dict[Item, float] | None, bool, int]] = []

    while queue:
        state, depth = queue.popleft()
        if state in visited or depth > max_depth:
            continue
        visited.add(state)

        is_terminal = strategy.is_terminal(state)
        action_name = policy.get(state)
        transitions = None

        if not is_terminal and action_name and action_name != "scour":
            currency = currency_by_name.get(action_name)
            if currency:
                transitions_raw = currency.apply(
                    base_modifiers, wanted_mods, state.clone()
                )
                if transitions_raw:
                    transitions = _process_transitions(transitions_raw, strategy)
                    if transitions:
                        for next_state in transitions.keys():
                            if next_state not in visited:
                                queue.append((next_state, depth + 1))

        state_info.append((
            state,
            action_name or "NONE",
            transitions,
            is_terminal,
            depth,
        ))

    # Sort by depth then by mod count
    state_info.sort(
        key=lambda x: (
            x[4],
            len(x[0].get_prefix_modifiers() + x[0].get_suffix_modifiers()),
        )
    )

    # Format output
    output_lines = [
        "Policy States:",
        "=" * 80,
        f"Total States: {len(state_info)}",
        "=" * 80,
    ]

    for state, action, transitions, is_terminal, depth in state_info:
        state_str = _format_item(state)
        terminal_marker = " [TERMINAL]" if is_terminal else ""
        output_lines.append(f"\nState (depth={depth}): {state_str}{terminal_marker}")
        output_lines.append(f"  Action: {action}")

        if transitions:
            output_lines.append("  Transitions:")
            sorted_transitions = sorted(
                transitions.items(), key=lambda x: x[1], reverse=True
            )
            for next_state, prob in sorted_transitions:
                next_str = _format_item(next_state)
                next_terminal = (
                    " [TERMINAL]" if strategy.is_terminal(next_state) else ""
                )
                output_lines.append(f"    -> {next_str} (p={prob:.2%}){next_terminal}")

    return "\n".join(output_lines)


def display_policy(
    policy: dict[Item, str],
    base_modifiers: list[ProcessedModifier],
    strategy: CraftStrategy,
) -> str:
    """Display policy in a simple readable format.

    Args:
        policy: The crafting policy (state -> action)
        base_modifiers: All possible modifiers (for naming)
        strategy: Crafting strategy (for terminal check)

    Returns:
        Formatted string showing all policy states and actions
    """
    from .constants import UNWANTED_MODIFIER

    def _get_mod_name(idx: int) -> str:
        if idx == UNWANTED_MODIFIER:
            return "Unwanted Mod"
        elif idx < len(base_modifiers):
            return base_modifiers[idx].modifier_name
        else:
            return f"Mod_{idx}"

    def _format_item(item: Item) -> str:
        prefix_names = [_get_mod_name(idx) for idx in item.get_prefix_modifiers()]
        suffix_names = [_get_mod_name(idx) for idx in item.get_suffix_modifiers()]
        all_mods = prefix_names + suffix_names
        mods_str = f"[{', '.join(all_mods)}]" if all_mods else "[]"
        rarity = ["Normal", "Magic", "Rare"][item.rarity()]
        return f"{mods_str} ({rarity})"

    lines = ["Policy:", "=" * 80]

    # Sort states for consistent output
    sorted_states = sorted(
        policy.items(),
        key=lambda x: (
            len(x[0].get_prefix_modifiers() + x[0].get_suffix_modifiers()),
            x[0].rarity(),
            str(x[0]._state_key()),
        ),
    )

    for state, action in sorted_states:
        is_terminal = strategy.is_terminal(state)
        terminal_marker = " [TERMINAL]" if is_terminal else ""
        lines.append(f"  {_format_item(state)}{terminal_marker}")
        lines.append(f"    → {action}")

    lines.append("=" * 80)
    return "\n".join(lines)


def display_policy_transitions(
    policy: dict[Item, str],
    currencies: list[Currency],
    base_modifiers: list[ProcessedModifier],
    wanted_mods: list[int],
    strategy: CraftStrategy,
    start_item: Item | None = None,
    max_depth: int = 10,
) -> str:
    """Display policy state transitions step by step.

    Shows each state, the action the policy chooses, and all possible next states
    with their probabilities.

    Args:
        policy: The crafting policy to follow
        currencies: Available currencies
        base_modifiers: All possible modifiers
        wanted_mods: Target modifier indices
        strategy: Crafting strategy
        start_item: Starting item (defaults to empty Item)
        max_depth: Maximum depth to explore from start state

    Returns:
        Formatted string showing state transitions
    """
    if start_item is None:
        start_item = Item()

    start_state = strategy.make_generic(start_item.clone())
    currency_by_name = {c.get_name(): c for c in currencies}

    def _get_mod_name(idx: int) -> str:
        if idx == UNWANTED_MODIFIER:
            return "Unwanted Mod"
        if idx < len(base_modifiers):
            return base_modifiers[idx].modifier_name
        return f"Mod_{idx}"

    def _format_item(item: Item) -> str:
        prefix_names = [_get_mod_name(idx) for idx in item.get_prefix_modifiers()]
        suffix_names = [_get_mod_name(idx) for idx in item.get_suffix_modifiers()]
        all_mods = prefix_names + suffix_names
        return f"[{', '.join(all_mods)}]" if all_mods else "[]"

    visited: set[Item] = set()
    queue: deque[tuple[Item, int]] = deque([(start_state, 0)])
    state_transitions: list[tuple[Item, str, dict[Item, float] | None, int]] = []

    while queue:
        state, depth = queue.popleft()
        if state in visited or depth > max_depth:
            continue
        visited.add(state)

        if strategy.is_terminal(state):
            state_transitions.append((state, "TERMINAL", None, depth))
            continue

        action_name = policy.get(state)
        if action_name is None:
            state_transitions.append((state, "NO_ACTION", None, depth))
            continue

        if action_name == "scour":
            state_transitions.append((state, "scour", None, depth))
            continue

        currency = currency_by_name.get(action_name)
        if currency is None:
            state_transitions.append((state, "NO_CURRENCY", None, depth))
            continue

        transitions_raw = currency.apply(base_modifiers, wanted_mods, state.clone())
        if transitions_raw is None:
            state_transitions.append((state, action_name, None, depth))
            continue

        transitions = _process_transitions(transitions_raw, strategy)
        if transitions is None:
            state_transitions.append((state, action_name, None, depth))
            continue

        state_transitions.append((state, action_name, transitions, depth))

        for next_state in transitions:
            if next_state not in visited:
                queue.append((next_state, depth + 1))

    output_lines = ["Policy State Transitions:", "=" * 80]

    for state, action, transitions, depth in state_transitions:
        state_str = _format_item(state)
        output_lines.append(f"\nState (depth={depth}): Mods: {state_str}")
        output_lines.append(f"  Action: {action}")

        if transitions:
            output_lines.append("  Transitions:")
            sorted_transitions = sorted(
                transitions.items(), key=lambda x: x[1], reverse=True
            )
            for next_state, prob in sorted_transitions:
                next_state_str = _format_item(next_state)
                is_terminal = " (TERMINAL)" if strategy.is_terminal(next_state) else ""
                output_lines.append(
                    f"    -> Mods: {next_state_str} (p={prob:.2%}){is_terminal}"
                )

    return "\n".join(output_lines)
