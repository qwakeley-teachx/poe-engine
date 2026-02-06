import pytest

from poe_engine.constants import NO_MODIFIER, Rarity
from poe_engine.item import Item


class TestItemCreation:
    def test_item_defaults(self) -> None:
        """Test Item created with default values."""
        item = Item()
        assert item.rarity() == Rarity.NORMAL
        assert item.get_prefix_modifiers() == []
        assert item.get_suffix_modifiers() == []

    def test_item_with_modifiers(self) -> None:
        """Test Item created with custom modifiers."""
        prefixes = [1, 2, NO_MODIFIER]
        suffixes = [10, 20, NO_MODIFIER]
        item = Item(prefix_modifiers=prefixes, suffix_modifiers=suffixes)

        assert item.get_prefix_modifiers() == [1, 2]
        assert item.get_suffix_modifiers() == [10, 20]

    def test_item_prefix_length_mismatch_raises(self) -> None:
        """Test Item creation with wrong prefix_modifiers length raises error."""
        with pytest.raises(ValueError, match="prefix_modifiers length must match max_prefix_slots"):
            Item(prefix_modifiers=[1, 2])  # Length 2, but max_prefix_slots is 3

    def test_item_suffix_length_mismatch_raises(self) -> None:
        """Test Item creation with wrong suffix_modifiers length raises error."""
        with pytest.raises(ValueError, match="suffix_modifiers length must match max_suffix_slots"):
            Item(suffix_modifiers=[1, 2])  # Length 2, but max_suffix_slots is 3


class TestModifierManagement:
    def test_add_prefix(self) -> None:
        """Test adding a prefix modifier."""
        item = Item()
        item.add_prefix(5)
        assert item.get_prefix_modifiers() == [5]

    def test_add_multiple_prefixes(self) -> None:
        """Test adding multiple prefix modifiers."""
        item = Item()
        item.add_prefix(3)
        item.add_prefix(1)
        item.add_prefix(2)
        assert sorted(item.get_prefix_modifiers()) == [1, 2, 3]

    def test_add_suffix(self) -> None:
        """Test adding a suffix modifier."""
        item = Item()
        item.add_suffix(10)
        assert item.get_suffix_modifiers() == [10]

    def test_add_multiple_suffixes(self) -> None:
        """Test adding multiple suffix modifiers."""
        item = Item()
        item.add_suffix(30)
        item.add_suffix(10)
        item.add_suffix(20)
        assert sorted(item.get_suffix_modifiers()) == [10, 20, 30]

    def test_add_prefix_full_raises(self) -> None:
        """Test adding prefix when max modifiers reached raises error."""
        item = Item()
        item.add_prefix(1)
        item.add_prefix(2)
        item.add_prefix(3)

        with pytest.raises(RuntimeError, match="Prefix modifiers are full"):
            item.add_prefix(4)

    def test_add_suffix_full_raises(self) -> None:
        """Test adding suffix when max modifiers reached raises error."""
        item = Item()
        item.add_suffix(1)
        item.add_suffix(2)
        item.add_suffix(3)

        with pytest.raises(RuntimeError, match="Suffix modifiers are full"):
            item.add_suffix(4)

    def test_prefix_and_suffix_independent(self) -> None:
        """Test that prefix and suffix modifiers are independent."""
        item = Item()
        item.add_prefix(1)
        item.add_prefix(2)
        item.add_suffix(10)
        item.add_suffix(20)

        assert item.get_prefix_modifiers() == [1, 2]
        assert item.get_suffix_modifiers() == [10, 20]


class TestRarity:
    def test_rarity_default(self) -> None:
        """Test item starts with NORMAL rarity."""
        item = Item()
        assert item.rarity() == Rarity.NORMAL

    def test_update_rarity_to_magic(self) -> None:
        """Test updating rarity to MAGIC."""
        item = Item()
        item.update_rarity(Rarity.MAGIC)
        assert item.rarity() == Rarity.MAGIC

    def test_update_rarity_to_rare(self) -> None:
        """Test updating rarity to RARE."""
        item = Item()
        item.update_rarity(Rarity.RARE)
        assert item.rarity() == Rarity.RARE

    def test_update_rarity_multiple_times(self) -> None:
        """Test updating rarity multiple times."""
        item = Item()
        item.update_rarity(Rarity.MAGIC)
        assert item.rarity() == Rarity.MAGIC
        item.update_rarity(Rarity.RARE)
        assert item.rarity() == Rarity.RARE


class TestClone:
    def test_clone_creates_independent_copy(self) -> None:
        """Test that clone creates independent copy."""
        item = Item()
        item.add_prefix(1)
        item.add_suffix(10)
        item.update_rarity(Rarity.MAGIC)

        cloned = item.clone()
        assert cloned.get_prefix_modifiers() == item.get_prefix_modifiers()
        assert cloned.get_suffix_modifiers() == item.get_suffix_modifiers()
        assert cloned.rarity() == item.rarity()

    def test_clone_is_independent(self) -> None:
        """Test that modifying clone doesn't affect original."""
        item = Item()
        item.add_prefix(1)

        cloned = item.clone()
        cloned.add_prefix(2)

        assert item.get_prefix_modifiers() == [1]
        assert cloned.get_prefix_modifiers() == [1, 2]

    def test_clone_rarity_is_independent(self) -> None:
        """Test that modifying clone's rarity doesn't affect original."""
        item = Item()
        item.update_rarity(Rarity.MAGIC)

        cloned = item.clone()
        cloned.update_rarity(Rarity.RARE)

        assert item.rarity() == Rarity.MAGIC
        assert cloned.rarity() == Rarity.RARE


class TestEquality:
    def test_equal_items(self) -> None:
        """Test items with same state are equal."""
        item1 = Item()
        item1.add_prefix(1)
        item1.add_suffix(10)

        item2 = Item()
        item2.add_prefix(1)
        item2.add_suffix(10)

        assert item1 == item2

    def test_different_prefixes(self) -> None:
        """Test items with different prefixes are not equal."""
        item1 = Item()
        item1.add_prefix(1)

        item2 = Item()
        item2.add_prefix(2)

        assert item1 != item2

    def test_different_suffixes(self) -> None:
        """Test items with different suffixes are not equal."""
        item1 = Item()
        item1.add_suffix(10)

        item2 = Item()
        item2.add_suffix(20)

        assert item1 != item2

    def test_different_rarity(self) -> None:
        """Test items with different rarity are not equal."""
        item1 = Item()
        item1.update_rarity(Rarity.NORMAL)

        item2 = Item()
        item2.update_rarity(Rarity.MAGIC)

        assert item1 != item2

    def test_not_equal_to_different_type(self) -> None:
        """Test item not equal to different type."""
        item = Item()
        assert item != "not an item"
        assert item != 42
        assert item is not None


class TestHash:
    def test_hash_consistency(self) -> None:
        """Test that same item has same hash."""
        item = Item()
        item.add_prefix(1)
        item.add_suffix(10)

        hash1 = hash(item)
        hash2 = hash(item)
        assert hash1 == hash2

    def test_equal_items_same_hash(self) -> None:
        """Test that equal items have same hash."""
        item1 = Item()
        item1.add_prefix(1)
        item1.update_rarity(Rarity.MAGIC)

        item2 = Item()
        item2.add_prefix(1)
        item2.update_rarity(Rarity.MAGIC)

        assert hash(item1) == hash(item2)

    def test_items_in_set(self) -> None:
        """Test that items can be used in sets."""
        item1 = Item()
        item1.add_prefix(1)

        item2 = Item()
        item2.add_prefix(1)

        item3 = Item()
        item3.add_prefix(2)

        items_set = {item1, item2, item3}
        # item1 and item2 are equal, so set should have 2 items
        assert len(items_set) == 2

    def test_items_in_dict(self) -> None:
        """Test that items can be used as dict keys."""
        item1 = Item()
        item1.add_prefix(1)

        item_dict = {item1: "value1"}

        item2 = Item()
        item2.add_prefix(1)

        assert item_dict[item2] == "value1"
