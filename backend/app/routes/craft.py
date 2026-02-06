from fastapi import APIRouter, HTTPException
import json
from pathlib import Path

from ..schemas import (
    ModifierInfo,
    ModListResponse,
    SolveRequest,
    SolveResponse,
    StatePolicy,
    TransitionInfo,
    BasesResponse,
)
from poe_engine.parser import get_mods
from poe_engine.item import Item
from poe_engine.constants import MetaMod
from poe_engine.currencies import (
    Transmutation,
    Alteration,
    Augmentation,
    Regal,
    Scour,
    Exalt,
    Alchemy,
    Annul,
    FracturingOrb,
    Imprint,
    PrefixToSuffix,
    SuffixToPrefix,
    PrefixesCannotBeChanged,
    SuffixesCannotBeChanged,
)
from poe_engine.craft import ModGroupStrategy
from poe_engine.mdp import (
    solve,
    generate_optimal_policy,
    evaluate_policy_expectations,
)

router = APIRouter(prefix="/craft", tags=["craft"])

# Map MetaMod enum values to display names
METAMOD_NAMES = {
    MetaMod.PREFIXES_CANNOT_BE_CHANGED: "Prefixes Cannot Be Changed",
    MetaMod.SUFFIXES_CANNOT_BE_CHANGED: "Suffixes Cannot Be Changed",
    MetaMod.CANNOT_ROLL_ATTACK: "Cannot Roll Attack Modifiers",
    MetaMod.CANNOT_ROLL_CASTER: "Cannot Roll Caster Modifiers",
}

# Load icon cache at startup
ICON_CACHE_PATH = Path(__file__).parent.parent.parent / "icon_cache.json"
_bases_cache: dict | None = None


def _get_bases_cache() -> dict:
    """Load bases cache from file (cached in memory)."""
    global _bases_cache
    if _bases_cache is None:
        if ICON_CACHE_PATH.exists():
            with open(ICON_CACHE_PATH) as f:
                _bases_cache = json.load(f)
        else:
            _bases_cache = {"categories": []}
    return _bases_cache


@router.get("/bases", response_model=BasesResponse)
async def get_bases():
    """Get all base types grouped by category, with icons."""
    cache = _get_bases_cache()
    return BasesResponse(**cache)


@router.get("/mods/{item_base_id}", response_model=ModListResponse)
async def get_modifiers(item_base_id: str):
    """Get all available modifiers for an item base."""
    try:
        mods = get_mods(item_base_id)
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Item base not found: {e}")

    modifiers = [
        ModifierInfo(
            index=i,
            name=mod.modifier_name,
            affix=mod.affix,
            tier=mod.tier,
            weight=mod.weight,
            values=mod.values,
            mtypes=mod.mtypes,
        )
        for i, mod in enumerate(mods)
    ]

    return ModListResponse(item_base_id=item_base_id, modifiers=modifiers)


@router.post("/solve", response_model=SolveResponse)
async def solve_craft(request: SolveRequest):
    """Solve for optimal crafting policy."""
    try:
        base_modifiers = get_mods(request.item_base_id)
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Item base not found: {e}")

    # Validate wanted mods
    for mod_idx in request.wanted_mods:
        if mod_idx < 0 or mod_idx >= len(base_modifiers):
            raise HTTPException(
                status_code=400,
                detail=f"Invalid mod index: {mod_idx}",
            )

    costs = request.currency_costs or {}
    enabled = set(request.enabled_currencies) if request.enabled_currencies else None
    
    # Build currency list, filtering by enabled if specified
    all_currencies = {
        "transmutation": Transmutation(costs.get("transmutation", 1)),
        "alteration": Alteration(costs.get("alteration", 1)),
        "augmentation": Augmentation(costs.get("augmentation", 1)),
        "regal": Regal(costs.get("regal", 1)),
        "scour": Scour(costs.get("scour", 1)),
        "exalt": Exalt(costs.get("exalt", 1)),
        "alchemy": Alchemy(costs.get("alchemy", 1)),
        "annul": Annul(costs.get("annul", 1)),
        "fracturing_orb": FracturingOrb(costs.get("fracturing_orb", 1)),
        "imprint": Imprint(costs.get("imprint", 1)),
        "prefix_to_suffix": PrefixToSuffix(costs.get("prefix_to_suffix", 1)),
        "suffix_to_prefix": SuffixToPrefix(costs.get("suffix_to_prefix", 1)),
        "prefixes_cannot_be_changed": PrefixesCannotBeChanged(costs.get("prefixes_cannot_be_changed", 1)),
        "suffixes_cannot_be_changed": SuffixesCannotBeChanged(costs.get("suffixes_cannot_be_changed", 1)),
    }
    
    if enabled:
        currencies = [c for name, c in all_currencies.items() if name in enabled]
    else:
        currencies = list(all_currencies.values())

    # When exact_mod=false, condense multiple tiers into one representative mod
    from poe_engine.parser import ProcessedModifier as PM
    condensed_wanted_mods: list[int] = []
    
    if request.exact_mod:
        # Each selected mod is used as-is
        condensed_wanted_mods = list(request.wanted_mods)
    else:
        # Group selected mods by modifier_name
        name_to_indices: dict[str, list[int]] = {}
        for mod_idx in request.wanted_mods:
            mod_name = base_modifiers[mod_idx].modifier_name
            if mod_name not in name_to_indices:
                name_to_indices[mod_name] = []
            name_to_indices[mod_name].append(mod_idx)
        
        # For each group, condense into one representative mod
        for mod_name, indices in name_to_indices.items():
            representative_idx = indices[0]
            
            # Sum weights of all selected tiers
            total_weight = sum(base_modifiers[i].weight for i in indices)
            
            # Get value range: min tier values to max tier values
            tier_values = [base_modifiers[i].values for i in indices]
            # Combine into a range string (e.g., "10-15" to "25-30" becomes "10-30")
            all_nums: list[int] = []
            for v in tier_values:
                if v:
                    for part in v.replace("-", " ").split():
                        try:
                            all_nums.append(int(part))
                        except ValueError:
                            pass
            if all_nums:
                combined_values = f"{min(all_nums)}-{max(all_nums)}"
            else:
                combined_values = base_modifiers[representative_idx].values
            
            # Update the representative mod with combined weight and values
            rep_mod = base_modifiers[representative_idx]
            base_modifiers[representative_idx] = PM(
                modifier_name=rep_mod.modifier_name,
                affix=rep_mod.affix,
                weight=total_weight,
                tier=rep_mod.tier,
                values=combined_values,
                mtypes=rep_mod.mtypes,
            )
            
            # Zero out the weights of other tiers in this group
            for idx in indices[1:]:
                old_mod = base_modifiers[idx]
                base_modifiers[idx] = PM(
                    modifier_name=old_mod.modifier_name,
                    affix=old_mod.affix,
                    weight=0,
                    tier=old_mod.tier,
                    values=old_mod.values,
                    mtypes=old_mod.mtypes,
                )
            
            condensed_wanted_mods.append(representative_idx)

    strategy = ModGroupStrategy(
        [{m} for m in condensed_wanted_mods],
        base_modifiers,
        allow_extra_mods=request.allow_extra_mods,
        exact_mod=True,  # Always exact now since we condensed
    )

    # Solve
    start_item = Item()
    _, q = solve(
        start_item,
        currencies,
        base_modifiers,
        condensed_wanted_mods,
        strategy=strategy,
        epsilon=1e-4,
        max_iterations=10000,
    )

    # Generate policy
    policy = generate_optimal_policy(q, strategy)

    # Evaluate
    steps, cost = evaluate_policy_expectations(
        policy,
        currencies,
        base_modifiers,
        condensed_wanted_mods,
        strategy=strategy,
        start_item=start_item,
    )

    # Format policy for response
    policy_states = []
    for state, action in policy.items():
        prefixes = state.get_prefix_modifiers()
        suffixes = state.get_suffix_modifiers()

        # Convert mod indices to names
        state_mods = []
        for mod_idx in prefixes + suffixes:
            if mod_idx == 65535:  # NO_MODIFIER
                continue
            elif mod_idx == 9001:  # UNWANTED_MODIFIER
                state_mods.append("Unwanted Mod")
            elif mod_idx in METAMOD_NAMES:
                state_mods.append(METAMOD_NAMES[mod_idx])
            elif 0 <= mod_idx < len(base_modifiers):
                state_mods.append(base_modifiers[mod_idx].modifier_name)

        policy_states.append(
            StatePolicy(
                state=state_mods,
                action=action,
                transitions=[],  # Could populate if needed
            )
        )

    return SolveResponse(
        expected_cost=cost,
        expected_steps=steps,
        policy=policy_states,
    )
