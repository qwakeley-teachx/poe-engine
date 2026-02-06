from dataclasses import dataclass
import json
import pathlib


@dataclass
class BItem:
    id_bitem: str
    id_base: str
    name_bitem: str
    drop_level: str
    properties: str | None
    requirements: str | None
    implicits: str | None
    exp: str
    imgurl: str
    is_legacy: str
    exmods: str | None


@dataclass
class Base:
    id_bgroup: str
    id_base: str
    name_base: str
    is_jewellery: str
    base_type: str
    has_childs: str
    master_base: str | None
    unique_notable: str
    enchant: str | None
    is_legacy: str


@dataclass
class BGroup:
    id_bgroup: str
    name_bgroup: str
    max_affix: str
    is_rare: str
    is_influenced: str
    is_fossil: str
    is_ess: str
    is_craftable: str
    is_notable: str
    is_catalyst: str
    has_items: str
    max_sockets: str


@dataclass
class Modifier:
    id_modifier: str
    modgroup: str | None
    modgroups: str | None
    affix: str
    id_mgroup: str | None
    name_modifier: str
    id_fossil: str | None
    mtypes: str | None
    meta: str | None
    mtags: str | None
    hybrid: str | None
    notable: str | None
    vex: str | None
    amg: str | None
    exkey: str | None
    ubt: str | None
    tgb: str | None
    hr: bool
    ha: bool


@dataclass
class MType:
    id_mtype: str
    poedb_id: str
    jewellery_tag: str
    harvest: str
    tangled: str
    parent_id: str | None
    name_mtype: str


@dataclass
class MGroup:
    id_mgroup: str
    name_mgroup: str
    is_influence: bool
    is_main: bool


@dataclass
class Tier:
    ilvl: str
    weighting: str
    nvalues: str
    tord: int
    alias: str | None


@dataclass
class ProcessedModifier:
    modifier_name: str
    affix: str
    weight: int
    tier: int
    values: str
    mtypes: list[str]

    def __hash__(self):
        return hash((
            self.modifier_name,
            self.affix,
            self.weight,
            self.tier,
            self.values,
            tuple(self.mtypes),
        ))

    def __eq__(self, other):
        if not isinstance(other, ProcessedModifier):
            return False
        return (
            self.modifier_name == other.modifier_name
            and self.affix == other.affix
            and self.weight == other.weight
            and self.tier == other.tier
            and self.values == other.values
            and self.mtypes == other.mtypes
        )


@dataclass
class Data:
    bitems: list[BItem]
    bases: list[Base]
    bgroups: list[BGroup]
    modifiers: list[Modifier]
    mgroups: list[MGroup]
    mtypes: list[MType]
    tiers: dict[str, dict[str, list[Tier]]]
    basemods: dict[str, list[str]]


def parse_data(filepath: str = "data.json") -> Data:
    with pathlib.Path(filepath).open() as f:
        parsed = json.load(f)

    bitems = [
        BItem(
            id_bitem=item["id_bitem"],
            id_base=item["id_base"],
            name_bitem=item["name_bitem"],
            drop_level=item["drop_level"],
            properties=item.get("properties"),
            requirements=item.get("requirements"),
            implicits=item.get("implicits"),
            exp=item["exp"],
            imgurl=item["imgurl"],
            is_legacy=item["is_legacy"],
            exmods=item.get("exmods"),
        )
        for item in parsed["bitems"]["seq"]
    ]

    bases = [
        Base(
            id_bgroup=base["id_bgroup"],
            id_base=base["id_base"],
            name_base=base["name_base"],
            is_jewellery=base["is_jewellery"],
            base_type=base["base_type"],
            has_childs=base["has_childs"],
            master_base=base.get("master_base"),
            unique_notable=base["unique_notable"],
            enchant=base.get("enchant"),
            is_legacy=base["is_legacy"],
        )
        for base in parsed["bases"]["seq"]
    ]

    bgroups = [
        BGroup(
            id_bgroup=bg["id_bgroup"],
            name_bgroup=bg["name_bgroup"],
            max_affix=bg["max_affix"],
            is_rare=bg["is_rare"],
            is_influenced=bg["is_influenced"],
            is_fossil=bg["is_fossil"],
            is_ess=bg["is_ess"],
            is_craftable=bg["is_craftable"],
            is_notable=bg["is_notable"],
            is_catalyst=bg["is_catalyst"],
            has_items=bg["has_items"],
            max_sockets=bg["max_sockets"],
        )
        for bg in parsed["bgroups"]["seq"]
    ]

    modifiers = [
        Modifier(
            id_modifier=mod["id_modifier"],
            modgroup=mod.get("modgroup"),
            modgroups=mod.get("modgroups"),
            affix=mod["affix"],
            id_mgroup=mod.get("id_mgroup"),
            name_modifier=mod["name_modifier"],
            id_fossil=mod.get("id_fossil"),
            mtypes=mod.get("mtypes"),
            meta=mod.get("meta"),
            mtags=mod.get("mtags"),
            hybrid=mod.get("hybrid"),
            notable=mod.get("notable"),
            vex=mod.get("vex"),
            amg=mod.get("amg"),
            exkey=mod.get("exkey"),
            ubt=mod.get("ubt"),
            tgb=mod.get("tgb"),
            hr=mod.get("hr", False),
            ha=mod.get("ha", False),
        )
        for mod in parsed["modifiers"]["seq"]
    ]

    mgroups = [
        MGroup(
            id_mgroup=mg["id_mgroup"],
            name_mgroup=mg["name_mgroup"],
            is_influence=mg["is_influence"] == "1",
            is_main=mg.get("is_main") == "1",
        )
        for mg in parsed["mgroups"]["seq"]
    ]

    mtypes = [
        MType(
            id_mtype=mt["id_mtype"],
            poedb_id=mt["poedb_id"],
            jewellery_tag=mt["jewellery_tag"],
            harvest=mt["harvest"],
            tangled=mt["tangled"],
            parent_id=mt.get("parent_id"),
            name_mtype=mt["name_mtype"],
        )
        for mt in parsed["mtypes"]["seq"]
    ]

    tiers: dict[str, dict[str, list[Tier]]] = {}
    for mod_id, base_dict in parsed["tiers"].items():
        tiers[mod_id] = {}
        for base_id, tier_list in base_dict.items():
            tiers[mod_id][base_id] = [
                Tier(
                    ilvl=t["ilvl"],
                    weighting=t["weighting"],
                    nvalues=t["nvalues"],
                    tord=t["tord"],
                    alias=t.get("alias"),
                )
                for t in tier_list
            ]

    basemods: dict[str, list[str]] = parsed["basemods"]

    return Data(
        bitems=bitems,
        bases=bases,
        bgroups=bgroups,
        modifiers=modifiers,
        mgroups=mgroups,
        mtypes=mtypes,
        tiers=tiers,
        basemods=basemods,
    )


_NON_BASE_KEYWORDS = (
    "shaper",
    "elder",
    "crusader",
    "warlord",
    "redeemer",
    "hunter",
    "delve",
    "fossil",
    "essence",
    "synth",
    "veiled",
    "eldritch",
    "searing",
    "eater",
)


def _is_base_affix(
    modifier: Modifier, influence_ids: set[str], base_mgroup_ids: set[str]
) -> bool:
    """Return False for influenced, fossil, crafted, or other special mods."""
    if modifier.meta:
        return False
    if modifier.id_fossil not in (None, "", "0"):
        return False
    if modifier.id_mgroup and modifier.id_mgroup in influence_ids:
        return False
    if modifier.id_mgroup and modifier.id_mgroup not in base_mgroup_ids:
        # Only the main base mod group should be eligible.
        return False

    text_blob = " ".join(
        str(part or "").lower()
        for part in (
            modifier.modgroup,
            modifier.modgroups,
            modifier.mtags,
            modifier.name_modifier,
        )
    )
    if any(keyword in text_blob for keyword in _NON_BASE_KEYWORDS):
        return False

    return True


def get_mods(base_mod_id: str, filepath: str = "data.json") -> list[ProcessedModifier]:
    data = parse_data(filepath)
    influence_ids = {
        mgroup.id_mgroup for mgroup in data.mgroups if mgroup.is_influence
    }
    base_mgroup_ids = {mgroup.id_mgroup for mgroup in data.mgroups if mgroup.is_main}

    item_mod_ids = data.basemods.get(base_mod_id)
    if item_mod_ids is None:
        raise ValueError(f"Base mod ID {base_mod_id} not found in basemods")

    processed_mods: list[ProcessedModifier] = []
    valid_affixes = ["prefix", "suffix"]

    for modifier in data.modifiers:
        if modifier.id_modifier not in item_mod_ids:
            continue
        if modifier.affix not in valid_affixes:
            continue
        if not _is_base_affix(modifier, influence_ids, base_mgroup_ids):
            continue

        # Get mtype names
        mtypes: list[str] = []
        type_string = modifier.mtypes or ""
        split_types = type_string.split("|") if type_string else []

        for t in split_types:
            for mtype in data.mtypes:
                if mtype.id_mtype == t:
                    mtypes.append(mtype.name_mtype)

        # Get tiers for this modifier and base
        mod_tiers = data.tiers.get(modifier.id_modifier, {})
        base_tiers = mod_tiers.get(base_mod_id, [])

        for i, tier in enumerate(base_tiers):
            processed_mods.append(
                ProcessedModifier(
                    modifier_name=modifier.name_modifier,
                    affix=modifier.affix,
                    weight=int(tier.weighting),
                    tier=i + 1,
                    values=tier.nvalues,
                    mtypes=mtypes.copy(),
                )
            )

    return processed_mods
