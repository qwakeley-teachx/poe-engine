from enum import IntEnum


class Rarity(IntEnum):
    NORMAL = 0
    MAGIC = 1
    RARE = 2


class MetaMod(IntEnum):
    PREFIXES_CANNOT_BE_CHANGED = -1
    SUFFIXES_CANNOT_BE_CHANGED = -2
    CANNOT_ROLL_ATTACK = -3
    CANNOT_ROLL_CASTER = -4


MAX_MODIFIERS: int = 3
NO_MODIFIER: int = 65535
GROUP_BASE_ID: int = 8000
UNWANTED_MODIFIER: int = 9001
MAX_ITEM_MODIFIERS: int = 6
