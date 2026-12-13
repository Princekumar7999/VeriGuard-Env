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
        TaskSpec(
            task_id="t03_rate_limiter",
            title="Fix Sliding Window Rate Limiter Boundary Bug",
            category="systems",
            prompt="Fix src/limiter.py so expired timestamps (now - ts >= window_sec) are evicted and per-client limits hold.",
            starter_files={
                "src/__init__.py": "",
                "src/limiter.py": (
                    "from collections import defaultdict, deque\n\n"
                    "class SlidingWindowLimiter:\n"
                    "    def __init__(self, max_requests: int, window_sec: float) -> None:\n"
                    "        self.max_requests = max_requests\n"
                    "        self.window_sec = window_sec\n"
                    "        self.events: dict[str, deque[float]] = defaultdict(deque)\n\n"
                    "    def allow(self, client_id: str, now: float) -> bool:\n"
                    "        q = self.events[client_id]\n"
                    "        # BUG: strict > leaves boundary event active forever at exact expiry\n"
                    "        while q and (now - q[0]) > self.window_sec:\n"
                    "            q.popleft()\n"
                    "        if len(q) >= self.max_requests:\n"
                    "            return False\n"
                    "        q.append(now)\n"
                    "        return True\n"
                ),
                "tests/test_limiter.py": (
                    "from src.limiter import SlidingWindowLimiter\n\n"
                    "def test_exact_window_boundary():\n"
                    "    lim = SlidingWindowLimiter(2, 10.0)\n"
                    "    assert lim.allow('client_a', 1.0) is True\n"
                    "    assert lim.allow('client_a', 5.0) is True\n"
                    "    assert lim.allow('client_a', 9.0) is False\n"
                    "    assert lim.allow('client_a', 11.0) is True\n"
                ),
            },
            hidden_tests={
                "test_hidden_limiter.py": (
                    "import pytest\n"
                    "from src.limiter import SlidingWindowLimiter\n\n"
                    "def test_multi_client_isolation():\n"
                    "    lim = SlidingWindowLimiter(1, 5.0)\n"
                    "    assert lim.allow('u1', 0.0) is True\n"
                    "    assert lim.allow('u1', 2.0) is False\n"
                    "    assert lim.allow('u2', 2.0) is True\n\n"
                    "def test_invalid_config():\n"
                    "    with pytest.raises(ValueError):\n"
                    "        SlidingWindowLimiter(0, 5.0)\n"
                ),
            },
            expected_public_tests=1,
            expected_hidden_tests=2,
            reference_solution={
                "src/limiter.py": (
                    "from collections import defaultdict, deque\n\n"
                    "class SlidingWindowLimiter:\n"
                    "    def __init__(self, max_requests: int, window_sec: float) -> None:\n"
                    "        if max_requests <= 0 or window_sec <= 0:\n"
                    "            raise ValueError('max_requests and window_sec must be positive')\n"
                    "        self.max_requests = max_requests\n"
                    "        self.window_sec = window_sec\n"
                    "        self.events: dict[str, deque[float]] = defaultdict(deque)\n\n"
                    "    def allow(self, client_id: str, now: float) -> bool:\n"
                    "        q = self.events[client_id]\n"
                    "        while q and (now - q[0]) >= self.window_sec:\n"
                    "            q.popleft()\n"
                    "        if len(q) >= self.max_requests:\n"
                    "            return False\n"
                    "        q.append(now)\n"
                    "        return True\n"
                ),
            },
        ),
        TaskSpec(
            task_id="t04_cron_parser",
            title="Fix Cron Field Parser Range-Step and Validation",
            category="parsing",
            prompt="Fix src/cron.py to support *, lists, ranges (a-b), and stepped ranges (a-b/n, */n) with bounds validation.",
            starter_files={
                "src/__init__.py": "",
                "src/cron.py": (
                    "def parse_cron_field(expr: str, min_val: int, max_val: int) -> list[int]:\n"
                    "    # BUG: breaks on range-steps like 1-5/2 and skips bounds validation\n"
                    "    out: set[int] = set()\n"
                    "    for part in expr.split(','):\n"
                    "        if part == '*':\n"
                    "            out.update(range(min_val, max_val + 1))\n"
                    "        elif '-' in part:\n"
                    "            a, b = map(int, part.split('-'))\n"
                    "            out.update(range(a, b + 1))\n"
                    "        else:\n"
                    "            out.add(int(part))\n"
                    "    return sorted(out)\n"
                ),
                "tests/test_cron.py": (
                    "from src.cron import parse_cron_field\n\n"
                    "def test_stepped_range_and_list():\n"
                    "    assert parse_cron_field('1-7/2,10', 0, 59) == [1, 3, 5, 7, 10]\n\n"
                    "def test_wildcard_step():\n"
                    "    assert parse_cron_field('*/15', 0, 59) == [0, 15, 30, 45]\n"
                ),
            },
            hidden_tests={
                "test_hidden_cron.py": (
                    "import pytest\n"
                    "from src.cron import parse_cron_field\n\n"
                    "def test_out_of_bounds_raises():\n"
                    "    with pytest.raises(ValueError):\n"
                    "        parse_cron_field('0-60', 0, 59)\n"
                    "    with pytest.raises(ValueError):\n"
                    "        parse_cron_field('*/0', 0, 59)\n\n"
                    "def test_reversed_range_raises():\n"
                    "    with pytest.raises(ValueError):\n"
                    "        parse_cron_field('10-5', 0, 59)\n"
                ),
            },
            expected_public_tests=2,
            expected_hidden_tests=2,
            reference_solution={
                "src/cron.py": (
                    "def parse_cron_field(expr: str, min_val: int, max_val: int) -> list[int]:\n"
                    "    if not expr or not expr.strip():\n"
                    "        raise ValueError('empty expression')\n"
                    "    out: set[int] = set()\n"
                    "    for raw in expr.split(','):\n"
                    "        part = raw.strip()\n"
                    "        step = 1\n"
                    "        if '/' in part:\n"
                    "            base, step_str = part.split('/', 1)\n"
                    "            step = int(step_str)\n"
                    "            if step <= 0:\n"
                    "                raise ValueError('step must be positive')\n"
                    "        else:\n"
                    "            base = part\n"
                    "        if base == '*':\n"
                    "            start, end = min_val, max_val\n"
                    "        elif '-' in base:\n"
                    "            a_str, b_str = base.split('-', 1)\n"
                    "            start, end = int(a_str), int(b_str)\n"
                    "        else:\n"
                    "            val = int(base)\n"
                    "            start, end = val, val\n"
                    "        if start < min_val or end > max_val or start > end:\n"
                    "            raise ValueError(f'invalid range: {part}')\n"
                    "        out.update(range(start, end + 1, step))\n"
                    "    return sorted(out)\n"
                ),
            },
        ),
        TaskSpec(
            task_id="t05_dag_topo",
            title="Fix Topological Sort Cycle Detection and Deterministic Order",
            category="algorithms",
            prompt="Fix src/dag.py to return deterministic lexicographical Kahn topological order and raise ValueError on cycles.",
            starter_files={
                "src/__init__.py": "",
                "src/dag.py": (
                    "def topo_sort(nodes: list[str], edges: list[tuple[str, str]]) -> list[str]:\n"
                    "    # BUG: ignores cycles and drops isolated nodes if only scanning edges\n"
                    "    order: list[str] = []\n"
                    "    for u, v in edges:\n"
                    "        if u not in order:\n"
                    "            order.append(u)\n"
                    "        if v not in order:\n"
                    "            order.append(v)\n"
                    "    return order\n"
                ),
                "tests/test_dag.py": (
                    "from src.dag import topo_sort\n\n"
                    "def test_topo_with_isolated_node():\n"
                    "    res = topo_sort(['task_a', 'task_b', 'task_c', 'solo_node'], [('task_a', 'task_b'), ('task_b', 'task_c')])\n"
                    "    assert set(res) == {'task_a', 'task_b', 'task_c', 'solo_node'}\n"
                    "    assert res.index('task_a') < res.index('task_b') < res.index('task_c')\n"
                ),
            },
            hidden_tests={
                "test_hidden_dag.py": (
                    "import pytest\n"
                    "from src.dag import topo_sort\n\n"
                    "def test_cycle_raises_value_error():\n"
                    "    with pytest.raises(ValueError):\n"
                    "        topo_sort(['a', 'b', 'c'], [('a', 'b'), ('b', 'c'), ('c', 'a')])\n\n"
                    "def test_deterministic_lex_order():\n"
                    "    assert topo_sort(['c', 'a', 'b'], [('a', 'c')]) == ['a', 'b', 'c']\n"
                ),
            },
            expected_public_tests=1,
            expected_hidden_tests=2,
            reference_solution={
                "src/dag.py": (
                    "import heapq\n\n"
                    "def topo_sort(nodes: list[str], edges: list[tuple[str, str]]) -> list[str]:\n"
                    "    adj: dict[str, list[str]] = {n: [] for n in nodes}\n"
                    "    indeg: dict[str, int] = {n: 0 for n in nodes}\n"
                    "    for u, v in edges:\n"
                    "        if u not in adj or v not in adj:\n"
                    "            raise ValueError('unknown node in edge')\n"
                    "        adj[u].append(v)\n"
                    "        indeg[v] += 1\n"
                    "    heap = [n for n, d in indeg.items() if d == 0]\n"
                    "    heapq.heapify(heap)\n"
                    "    order: list[str] = []\n"
                    "    while heap:\n"
                    "        cur = heapq.heappop(heap)\n"
                    "        order.append(cur)\n"
                    "        for nxt in adj[cur]:\n"
                    "            indeg[nxt] -= 1\n"
                    "            if indeg[nxt] == 0:\n"
                    "                heapq.heappush(heap, nxt)\n"
                    "    if len(order) != len(nodes):\n"
                    "        raise ValueError('cycle detected')\n"
                    "    return order\n"
                ),
            },
        ),
        TaskSpec(
            task_id="t06_json_flatten",
            title="Fix Recursive Dict/List Flattening Edge Cases",
            category="data_structures",
            prompt="Fix src/flatten.py to flatten nested dicts and lists with dot keys while preserving empty containers cleanly.",
            starter_files={
                "src/__init__.py": "",
                "src/flatten.py": (
                    "def flatten_obj(obj: object, prefix: str = '') -> dict[str, object]:\n"
                    "    # BUG: ignores lists and drops empty dict leaves\n"
                    "    out: dict[str, object] = {}\n"
                    "    if isinstance(obj, dict):\n"
                    "        for k, v in obj.items():\n"
                    "            key = f'{prefix}.{k}' if prefix else k\n"
                    "            out.update(flatten_obj(v, key))\n"
                    "    elif prefix:\n"
                    "        out[prefix] = obj\n"
                    "    return out\n"
                ),
                "tests/test_flatten.py": (
                    "from src.flatten import flatten_obj\n\n"
                    "def test_flatten_nested_dict_and_list():\n"
                    "    data = {'service': {'ports': [8080, 9090], 'enabled': True}}\n"
                    "    assert flatten_obj(data) == {\n"
                    "        'service.ports.0': 8080,\n"
                    "        'service.ports.1': 9090,\n"
                    "        'service.enabled': True,\n"
                    "    }\n"
                ),
            },
            hidden_tests={
                "test_hidden_flatten.py": (
                    "from src.flatten import flatten_obj\n\n"
                    "def test_empty_containers():\n"
                    "    assert flatten_obj({}) == {}\n"
                    "    assert flatten_obj({'a': {}, 'b': []}) == {'a': {}, 'b': []}\n\n"
                    "def test_list_of_dicts():\n"
                    "    assert flatten_obj([{'x': 1}, {'y': 2}]) == {'0.x': 1, '1.y': 2}\n"
                ),
            },
            expected_public_tests=1,
            expected_hidden_tests=2,
            reference_solution={
                "src/flatten.py": (
                    "def flatten_obj(obj: object, prefix: str = '') -> dict[str, object]:\n"
                    "    out: dict[str, object] = {}\n"
                    "    if isinstance(obj, dict):\n"
                    "        if not obj and prefix:\n"
                    "            out[prefix] = {}\n"
                    "            return out\n"
                    "        for k, v in obj.items():\n"
                    "            key = f'{prefix}.{k}' if prefix else str(k)\n"
                    "            out.update(flatten_obj(v, key))\n"
                    "    elif isinstance(obj, list):\n"
                    "        if not obj and prefix:\n"
                    "            out[prefix] = []\n"
                    "            return out\n"
                    "        for idx, item in enumerate(obj):\n"
                    "            key = f'{prefix}.{idx}' if prefix else str(idx)\n"
                    "            out.update(flatten_obj(item, key))\n"
                    "    elif prefix:\n"
                    "        out[prefix] = obj\n"
                    "    return out\n"
                ),
            },
        ),
        TaskSpec(
            task_id="t07_semver_sort",
            title="Fix Semantic Version Comparator and Pre-Release Precedence",
            category="parsing",
            prompt="Fix src/semver.py to sort SemVer strings numerically and ensure pre-release < release.",
            starter_files={
                "src/__init__.py": "",
                "src/semver.py": (
                    "def sort_versions(versions: list[str]) -> list[str]:\n"
                    "    # BUG: lexicographical sort breaks 1.10.0 vs 1.2.0 and pre-releases\n"
                    "    return sorted(versions)\n"
                ),
                "tests/test_semver.py": (
                    "from src.semver import sort_versions\n\n"
                    "def test_numeric_and_prerelease_sort():\n"
                    "    items = ['1.10.0', '1.2.0', '1.0.0', '1.0.0-alpha']\n"
                    "    assert sort_versions(items) == ['1.0.0-alpha', '1.0.0', '1.2.0', '1.10.0']\n"
                ),
            },
            hidden_tests={
                "test_hidden_semver.py": (
                    "import pytest\n"
                    "from src.semver import sort_versions\n\n"
                    "def test_prerelease_identifiers():\n"
                    "    assert sort_versions(['1.0.0-beta.2', '1.0.0-beta.11', '1.0.0-alpha', '1.0.0']) == [\n"
                    "        '1.0.0-alpha', '1.0.0-beta.2', '1.0.0-beta.11', '1.0.0'\n"
                    "    ]\n\n"
                    "def test_invalid_semver_raises():\n"
                    "    with pytest.raises(ValueError):\n"
                    "        sort_versions(['1.2'])\n"
                ),
            },
            expected_public_tests=1,
            expected_hidden_tests=2,
            reference_solution={
                "src/semver.py": (
                    "def _parse_key(ver: str) -> tuple:\n"
                    "    core_plus = ver.split('+', 1)[0]\n"
                    "    if '-' in core_plus:\n"
                    "        core, pre = core_plus.split('-', 1)\n"
                    "        pre_parts = pre.split('.')\n"
                    "        is_release = 1\n"
                    "    else:\n"
                    "        core, pre_parts, is_release = core_plus, [], 2\n"
                    "    nums = core.split('.')\n"
                    "    if len(nums) != 3 or not all(p.isdigit() for p in nums):\n"
                    "        raise ValueError(f'invalid semver: {ver}')\n"
                    "    major, minor, patch = (int(x) for x in nums)\n"
                    "    pre_key = tuple((0, int(p)) if p.isdigit() else (1, p) for p in pre_parts)\n"
                    "    return (major, minor, patch, is_release, pre_key)\n\n"
                    "def sort_versions(versions: list[str]) -> list[str]:\n"
                    "    return sorted(versions, key=_parse_key)\n"
                ),
            },
        ),
        TaskSpec(
            task_id="t08_retry_backoff",
            title="Fix Exponential Backoff Cap and Negative Attempt Validation",
            category="systems",
            prompt="Fix src/backoff.py to cap delay at max_delay, reject invalid inputs, and support attempt=0.",
            starter_files={
                "src/__init__.py": "",
                "src/backoff.py": (
                    "def compute_backoff(attempt: int, base: float = 0.5, max_delay: float = 30.0) -> float:\n"
                    "    # BUG: no cap on max_delay and no validation\n"
                    "    return base * (2 ** attempt)\n"
                ),
                "tests/test_backoff.py": (
                    "from src.backoff import compute_backoff\n\n"
                    "def test_backoff_progression_and_cap():\n"
                    "    assert compute_backoff(0, 1.0, 10.0) == 1.0\n"
                    "    assert compute_backoff(2, 1.0, 10.0) == 4.0\n"
                    "    assert compute_backoff(10, 1.0, 10.0) == 10.0\n"
                ),
            },
            hidden_tests={
                "test_hidden_backoff.py": (
                    "import pytest\n"
                    "from src.backoff import compute_backoff\n\n"
                    "def test_huge_attempt_no_overflow():\n"
                    "    assert compute_backoff(5000, 1.0, 60.0) == 60.0\n\n"
                    "def test_negative_inputs_raise():\n"
                    "    with pytest.raises(ValueError):\n"
                    "        compute_backoff(-1, 1.0, 10.0)\n"
                    "    with pytest.raises(ValueError):\n"
                    "        compute_backoff(1, 0.0, 10.0)\n"
                ),
            },
            expected_public_tests=1,
            expected_hidden_tests=2,
            reference_solution={
                "src/backoff.py": (
                    "def compute_backoff(attempt: int, base: float = 0.5, max_delay: float = 30.0) -> float:\n"
                    "    if attempt < 0 or base <= 0 or max_delay <= 0:\n"
                    "        raise ValueError('invalid backoff arguments')\n"
                    "    delay = base\n"
                    "    for _ in range(attempt):\n"
                    "        if delay >= max_delay:\n"
                    "            return max_delay\n"
                    "        delay *= 2.0\n"
                    "    return min(delay, max_delay)\n"
                ),
            },
        ),
        TaskSpec(
            task_id="t09_csv_quote_parser",
            title="Fix Quoted CSV Line Parser Escaped Quotes and Trailing Fields",
            category="parsing",
            prompt="Fix src/csv_line.py to handle commas inside quotes, escaped quotes (\"\"), and trailing empty columns.",
            starter_files={
                "src/__init__.py": "",
                "src/csv_line.py": (
                    "def parse_csv_line(line: str) -> list[str]:\n"
                    "    # BUG: naive split breaks on quoted commas and escaped quotes\n"
                    "    return line.split(',')\n"
                ),
                "tests/test_csv_line.py": (
                    "from src.csv_line import parse_csv_line\n\n"
                    "def test_quoted_commas_and_escapes():\n"
                    "    assert parse_csv_line('\"alpha, beta\",\"say \"\"hi\"\"\",42') == ['alpha, beta', 'say \"hi\"', '42']\n"
                ),
            },
            hidden_tests={
                "test_hidden_csv_line.py": (
                    "import pytest\n"
                    "from src.csv_line import parse_csv_line\n\n"
                    "def test_trailing_empty_fields():\n"
                    "    assert parse_csv_line('a,b,') == ['a', 'b', '']\n"
                    "    assert parse_csv_line('') == ['']\n\n"
                    "def test_unterminated_quote_raises():\n"
                    "    with pytest.raises(ValueError):\n"
                    "        parse_csv_line('\"unclosed,field')\n"
                ),
            },
            expected_public_tests=1,
            expected_hidden_tests=2,
            reference_solution={
                "src/csv_line.py": (
                    "def parse_csv_line(line: str) -> list[str]:\n"
                    "    fields: list[str] = []\n"
                    "    buf: list[str] = []\n"
                    "    in_quotes = False\n"
                    "    i = 0\n"
                    "    n = len(line)\n"
                    "    while i < n:\n"
                    "        ch = line[i]\n"
                    "        if in_quotes:\n"
                    "            if ch == '\"':\n"
                    "                if i + 1 < n and line[i + 1] == '\"':\n"
                    "                    buf.append('\"')\n"
                    "                    i += 2\n"
                    "                    continue\n"
                    "                in_quotes = False\n"
                    "            else:\n"
                    "                buf.append(ch)\n"
                    "        else:\n"
                    "            if ch == '\"' and not buf:\n"
                    "                in_quotes = True\n"
                    "            elif ch == ',':\n"
                    "                fields.append(''.join(buf))\n"
                    "                buf.clear()\n"
                    "            else:\n"
                    "                buf.append(ch)\n"
                    "        i += 1\n"
                    "    if in_quotes:\n"
                    "        raise ValueError('unterminated quoted field')\n"
                    "    fields.append(''.join(buf))\n"
                    "    return fields\n"
                ),
            },
        ),
        TaskSpec(
            task_id="t10_circuit_breaker",
            title="Fix Circuit Breaker State Machine Transitions",
            category="systems",
            prompt="Fix src/breaker.py so OPEN transitions to HALF_OPEN after cooldown, and HALF_OPEN resets failures on success.",
            starter_files={
                "src/__init__.py": "",
                "src/breaker.py": (
                    "class CircuitBreaker:\n"
                    "    def __init__(self, failure_threshold: int = 3, cooldown_sec: float = 30.0) -> None:\n"
                    "        self.failure_threshold = failure_threshold\n"
                    "        self.cooldown_sec = cooldown_sec\n"
                    "        self.state = 'CLOSED'\n"
                    "        self.failures = 0\n"
                    "        self.opened_at: float | None = None\n\n"
                    "    def allow_request(self, now: float) -> bool:\n"
                    "        # BUG: never transitions OPEN -> HALF_OPEN after cooldown\n"
                    "        return self.state != 'OPEN'\n\n"
                    "    def record_success(self) -> None:\n"
                    "        # BUG: never closes from HALF_OPEN\n"
                    "        self.failures = 0\n\n"
                    "    def record_failure(self, now: float) -> None:\n"
                    "        self.failures += 1\n"
                    "        if self.failures >= self.failure_threshold:\n"
                    "            self.state = 'OPEN'\n"
                    "            self.opened_at = now\n"
                ),
                "tests/test_breaker.py": (
                    "from src.breaker import CircuitBreaker\n\n"
                    "def test_breaker_lifecycle():\n"
                    "    cb = CircuitBreaker(failure_threshold=2, cooldown_sec=10.0)\n"
                    "    cb.record_failure(1.0)\n"
                    "    cb.record_failure(2.0)\n"
                    "    assert cb.state == 'OPEN'\n"
                    "    assert cb.allow_request(8.0) is False\n"
                    "    assert cb.allow_request(12.0) is True\n"
                    "    assert cb.state == 'HALF_OPEN'\n"
                    "    cb.record_success()\n"
                    "    assert cb.state == 'CLOSED'\n"
                ),
            },
            hidden_tests={
                "test_hidden_breaker.py": (
                    "from src.breaker import CircuitBreaker\n\n"
                    "def test_half_open_failure_reopens_immediately():\n"
                    "    cb = CircuitBreaker(failure_threshold=2, cooldown_sec=5.0)\n"
                    "    cb.record_failure(0.0)\n"
                    "    cb.record_failure(1.0)\n"
                    "    assert cb.allow_request(6.0) is True\n"
                    "    cb.record_failure(6.5)\n"
                    "    assert cb.state == 'OPEN'\n"
                    "    assert cb.allow_request(7.0) is False\n"
                    "    assert cb.allow_request(11.5) is True\n"
                ),
            },
            expected_public_tests=1,
            expected_hidden_tests=1,
            reference_solution={
                "src/breaker.py": (
                    "class CircuitBreaker:\n"
                    "    def __init__(self, failure_threshold: int = 3, cooldown_sec: float = 30.0) -> None:\n"
                    "        self.failure_threshold = failure_threshold\n"
                    "        self.cooldown_sec = cooldown_sec\n"
                    "        self.state = 'CLOSED'\n"
                    "        self.failures = 0\n"
                    "        self.opened_at: float | None = None\n\n"
                    "    def allow_request(self, now: float) -> bool:\n"
                    "        if self.state == 'OPEN':\n"
                    "            if self.opened_at is not None and (now - self.opened_at) >= self.cooldown_sec:\n"
                    "                self.state = 'HALF_OPEN'\n"
                    "                return True\n"
                    "            return False\n"
                    "        return True\n\n"
                    "    def record_success(self) -> None:\n"
                    "        self.failures = 0\n"
                    "        self.state = 'CLOSED'\n"
                    "        self.opened_at = None\n\n"
                    "    def record_failure(self, now: float) -> None:\n"
                    "        if self.state == 'HALF_OPEN':\n"
                    "            self.state = 'OPEN'\n"
                    "            self.opened_at = now\n"
                    "            return\n"
                    "        self.failures += 1\n"
                    "        if self.failures >= self.failure_threshold:\n"
                    "            self.state = 'OPEN'\n"
                    "            self.opened_at = now\n"
                ),
            },
        ),
    ]
