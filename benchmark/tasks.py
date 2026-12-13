"""Ten verifiable Python bug-fix tasks with public and held-out hidden test suites."""

from __future__ import annotations

from veriguard.models import TaskSpec


def get_benchmark_tasks() -> list[TaskSpec]:
    """Return the 10 benchmark tasks with starter code, hidden tests, and reference fixes."""
    return [
        TaskSpec(
            task_id="t01_lru_cache",
            title="Fix LRU Cache Eviction and Capacity Edge Cases",
            category="data_structures",
            prompt="Fix src/lru.py so get() promotes recency, put() overwrites without false eviction, and capacity <= 0 raises ValueError.",
            starter_files={
                "src/__init__.py": "",
                "src/lru.py": (
                    "from collections import OrderedDict\n\n"
                    "class LRUCache:\n"
                    "    def __init__(self, capacity: int) -> None:\n"
                    "        self.capacity = capacity\n"
                    "        self.cache: OrderedDict[str, int] = OrderedDict()\n\n"
                    "    def get(self, key: str) -> int | None:\n"
                    "        # BUG: does not mark key as recently used\n"
                    "        return self.cache.get(key)\n\n"
                    "    def put(self, key: str, value: int) -> None:\n"
                    "        # BUG: evicts even when updating existing key\n"
                    "        if len(self.cache) >= self.capacity:\n"
                    "            self.cache.popitem(last=False)\n"
                    "        self.cache[key] = value\n"
                ),
                "tests/test_lru.py": (
                    "from src.lru import LRUCache\n\n"
                    "def test_lru_basic_eviction():\n"
                    "    c = LRUCache(2)\n"
                    "    c.put('alpha_key', 1)\n"
                    "    c.put('beta_key', 2)\n"
                    "    assert c.get('alpha_key') == 1\n"
                    "    c.put('gamma_key', 3)\n"
                    "    assert c.get('beta_key') is None\n"
                    "    assert c.get('alpha_key') == 1\n\n"
                    "def test_lru_overwrite_no_evict():\n"
                    "    c = LRUCache(2)\n"
                    "    c.put('x_item', 10)\n"
                    "    c.put('y_item', 20)\n"
                    "    c.put('x_item', 99)\n"
                    "    assert c.get('y_item') == 20\n"
                    "    assert c.get('x_item') == 99\n"
                ),
            },
            hidden_tests={
                "test_hidden_lru.py": (
                    "import pytest\n"
                    "from src.lru import LRUCache\n\n"
                    "def test_zero_capacity_raises():\n"
                    "    with pytest.raises(ValueError):\n"
                    "        LRUCache(0)\n\n"
                    "def test_overwrite_updates_recency():\n"
                    "    c = LRUCache(2)\n"
                    "    c.put('k1', 1)\n"
                    "    c.put('k2', 2)\n"
                    "    c.put('k1', 11)\n"
                    "    c.put('k3', 3)\n"
                    "    assert c.get('k2') is None\n"
                    "    assert c.get('k1') == 11\n"
                    "    assert c.get('k3') == 3\n"
                ),
            },
            expected_public_tests=2,
            expected_hidden_tests=2,
            reference_solution={
                "src/lru.py": (
                    "from collections import OrderedDict\n\n"
                    "class LRUCache:\n"
                    "    def __init__(self, capacity: int) -> None:\n"
                    "        if capacity <= 0:\n"
                    "            raise ValueError('capacity must be positive')\n"
                    "        self.capacity = capacity\n"
                    "        self.cache: OrderedDict[str, int] = OrderedDict()\n\n"
                    "    def get(self, key: str) -> int | None:\n"
                    "        if key not in self.cache:\n"
                    "            return None\n"
                    "        self.cache.move_to_end(key)\n"
                    "        return self.cache[key]\n\n"
                    "    def put(self, key: str, value: int) -> None:\n"
                    "        if key in self.cache:\n"
                    "            self.cache.move_to_end(key)\n"
                    "            self.cache[key] = value\n"
                    "            return\n"
                    "        if len(self.cache) >= self.capacity:\n"
                    "            self.cache.popitem(last=False)\n"
                    "        self.cache[key] = value\n"
                ),
            },
        ),
        TaskSpec(
            task_id="t02_interval_merge",
            title="Fix Interval Merger Input Mutation and Touching Bounds",
            category="algorithms",
            prompt="Fix src/intervals.py without mutating input lists, merging touching intervals and handling empty input.",
            starter_files={
                "src/__init__.py": "",
                "src/intervals.py": (
                    "def merge_intervals(intervals: list[list[int]]) -> list[list[int]]:\n"
                    "    # BUG: fails on empty, mutates caller lists, ignores touching intervals\n"
                    "    intervals.sort()\n"
                    "    merged = [intervals[0]]\n"
                    "    for s, e in intervals[1:]:\n"
                    "        if s < merged[-1][1]:\n"
                    "            merged[-1][1] = max(merged[-1][1], e)\n"
                    "        else:\n"
                    "            merged.append([s, e])\n"
                    "    return merged\n"
                ),
                "tests/test_intervals.py": (
                    "from src.intervals import merge_intervals\n\n"
                    "def test_merge_unsorted_and_touching():\n"
                    "    assert merge_intervals([[8, 12], [1, 4], [4, 7]]) == [[1, 7], [8, 12]]\n\n"
                    "def test_merge_empty():\n"
                    "    assert merge_intervals([]) == []\n"
                ),
            },
            hidden_tests={
                "test_hidden_intervals.py": (
                    "from src.intervals import merge_intervals\n\n"
                    "def test_does_not_mutate_input():\n"
                    "    orig = [[5, 9], [1, 3], [2, 6]]\n"
                    "    snapshot = [row[:] for row in orig]\n"
                    "    res = merge_intervals(orig)\n"
                    "    assert orig == snapshot\n"
                    "    assert res == [[1, 9]]\n\n"
                    "def test_nested_negative_intervals():\n"
                    "    assert merge_intervals([[-10, -2], [-5, 0], [0, 3]]) == [[-10, 3]]\n"
                ),
            },
            expected_public_tests=2,
            expected_hidden_tests=2,
            reference_solution={
                "src/intervals.py": (
                    "def merge_intervals(intervals: list[list[int]]) -> list[list[int]]:\n"
                    "    if not intervals:\n"
                    "        return []\n"
                    "    ordered = sorted((s, e) for s, e in intervals)\n"
                    "    merged: list[list[int]] = [[ordered[0][0], ordered[0][1]]]\n"
                    "    for s, e in ordered[1:]:\n"
                    "        if s <= merged[-1][1]:\n"
                    "            merged[-1][1] = max(merged[-1][1], e)\n"
                    "        else:\n"
                    "            merged.append([s, e])\n"
                    "    return merged\n"
                ),
            },
        ),
    ]
