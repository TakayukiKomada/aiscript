"""
30 HumanEval-style tasks — Python canonical solutions.
These cover a broad range of programming patterns.
Each has: function signature, canonical solution, test cases.
"""

HUMANEVAL_30 = [
    {
        "id": "HE_001", "name": "has_close_elements",
        "python": '''
def has_close_elements(numbers, threshold):
    for i in range(len(numbers)):
        for j in range(i + 1, len(numbers)):
            if abs(numbers[i] - numbers[j]) < threshold:
                return True
    return False
''',
        "tests": [([1.0, 2.0, 3.9, 4.0, 5.0, 2.2], 0.3, True), ([1.0, 2.0, 5.9, 4.0], 0.05, False)]
    },
    {
        "id": "HE_002", "name": "truncate_number",
        "python": '''
def truncate_number(number):
    return number - int(number)
''',
        "tests": [(3.5, None, 0.5)]
    },
    {
        "id": "HE_003", "name": "below_zero",
        "python": '''
def below_zero(operations):
    balance = 0
    for op in operations:
        balance = balance + op
        if balance < 0:
            return True
    return False
''',
        "tests": [([1, 2, 3], None, False), ([1, 2, -4, 5], None, True)]
    },
    {
        "id": "HE_004", "name": "mean_absolute_deviation",
        "python": '''
def mean_absolute_deviation(numbers):
    mean = 0
    for x in numbers:
        mean = mean + x
    mean = mean / len(numbers)
    total = 0
    for x in numbers:
        total = total + abs(x - mean)
    return total / len(numbers)
''',
        "tests": [([1.0, 2.0, 3.0, 4.0], None, 1.0)]
    },
    {
        "id": "HE_005", "name": "intersperse",
        "python": '''
def intersperse(numbers, delimeter):
    if not numbers:
        return []
    result = [numbers[0]]
    for i in range(1, len(numbers)):
        result.append(delimeter)
        result.append(numbers[i])
    return result
''',
        "tests": [([1, 2, 3], 4, [1, 4, 2, 4, 3]), ([], 4, [])]
    },
    {
        "id": "HE_006", "name": "parse_nested_parens_max_depth",
        "python": '''
def max_depth(s):
    depth = 0
    max_d = 0
    for c in s:
        if c == "(":
            depth = depth + 1
            if depth > max_d:
                max_d = depth
        elif c == ")":
            depth = depth - 1
    return max_d
''',
        "tests": [("(()())", None, 2), ("((()))", None, 3), ("()", None, 1)]
    },
    {
        "id": "HE_007", "name": "filter_by_prefix",
        "python": '''
def filter_by_prefix(strings, prefix):
    result = []
    for s in strings:
        if len(s) >= len(prefix) and s[:len(prefix)] == prefix:
            result.append(s)
    return result
''',
        "tests": [(["abc", "bcd", "abd", "cde"], "ab", ["abc", "abd"])]
    },
    {
        "id": "HE_008", "name": "sum_product",
        "python": '''
def sum_product(numbers):
    s = 0
    p = 1
    for n in numbers:
        s = s + n
        p = p * n
    return [s, p]
''',
        "tests": [([1, 2, 3, 4], None, [10, 24]), ([], None, [0, 1])]
    },
    {
        "id": "HE_009", "name": "rolling_max",
        "python": '''
def rolling_max(numbers):
    result = []
    current_max = numbers[0]
    for n in numbers:
        if n > current_max:
            current_max = n
        result.append(current_max)
    return result
''',
        "tests": [([1, 2, 3, 2, 3, 4, 2], None, [1, 2, 3, 3, 3, 4, 4])]
    },
    {
        "id": "HE_010", "name": "is_palindrome",
        "python": '''
def is_palindrome(s):
    n = len(s)
    for i in range(n // 2):
        if s[i] != s[n - 1 - i]:
            return False
    return True
''',
        "tests": [("racecar", None, True), ("hello", None, False), ("", None, True)]
    },
    {
        "id": "HE_011", "name": "remove_duplicates",
        "python": '''
def remove_duplicates(numbers):
    result = []
    for n in numbers:
        found = False
        for r in result:
            if r == n:
                found = True
        if not found:
            result.append(n)
    return result
''',
        "tests": [([1, 2, 3, 2, 4, 1], None, [1, 2, 3, 4])]
    },
    {
        "id": "HE_012", "name": "flip_case",
        "python": '''
def flip_case(s):
    result = ""
    for c in s:
        if c >= "a" and c <= "z":
            result = result + chr(ord(c) - 32)
        elif c >= "A" and c <= "Z":
            result = result + chr(ord(c) + 32)
        else:
            result = result + c
    return result
''',
        "tests": [("Hello", None, "hELLO")]
    },
    {
        "id": "HE_013", "name": "count_upper",
        "python": '''
def count_upper(s):
    count = 0
    for c in s:
        if c >= "A" and c <= "Z":
            count = count + 1
    return count
''',
        "tests": [("Hello World", None, 2), ("abc", None, 0)]
    },
    {
        "id": "HE_014", "name": "find_max",
        "python": '''
def find_max(arr):
    m = arr[0]
    for i in range(1, len(arr)):
        if arr[i] > m:
            m = arr[i]
    return m
''',
        "tests": [([3, 7, 2, 9, 1], None, 9)]
    },
    {
        "id": "HE_015", "name": "find_min",
        "python": '''
def find_min(arr):
    m = arr[0]
    for i in range(1, len(arr)):
        if arr[i] < m:
            m = arr[i]
    return m
''',
        "tests": [([3, 7, 2, 9, 1], None, 1)]
    },
    {
        "id": "HE_016", "name": "count_evens",
        "python": '''
def count_evens(arr):
    count = 0
    for x in arr:
        if x % 2 == 0:
            count = count + 1
    return count
''',
        "tests": [([1, 2, 3, 4, 5, 6], None, 3)]
    },
    {
        "id": "HE_017", "name": "sum_of_squares",
        "python": '''
def sum_of_squares(n):
    total = 0
    for i in range(1, n + 1):
        total = total + i * i
    return total
''',
        "tests": [(3, None, 14), (5, None, 55)]
    },
    {
        "id": "HE_018", "name": "power",
        "python": '''
def power(base, exp):
    result = 1
    for i in range(exp):
        result = result * base
    return result
''',
        "tests": [(2, 10, 1024), (3, 3, 27)]
    },
    {
        "id": "HE_019", "name": "abs_value",
        "python": '''
def abs_value(x):
    if x < 0:
        return -x
    return x
''',
        "tests": [(-5, None, 5), (3, None, 3), (0, None, 0)]
    },
    {
        "id": "HE_020", "name": "clamp",
        "python": '''
def clamp(x, lo, hi):
    if x < lo:
        return lo
    if x > hi:
        return hi
    return x
''',
        "tests": [(5, 1, 10, 5), (-3, 0, 100, 0), (200, 0, 100, 100)]
    },
    {
        "id": "HE_021", "name": "flatten",
        "python": '''
def flatten(lst):
    result = []
    for item in lst:
        if isinstance(item, list):
            for sub in flatten(item):
                result.append(sub)
        else:
            result.append(item)
    return result
''',
        "tests": [([[1, [2, 3]], [4, 5]], None, [1, 2, 3, 4, 5])]
    },
    {
        "id": "HE_022", "name": "nth_fibonacci",
        "python": '''
def nth_fibonacci(n):
    if n < 2:
        return n
    a = 0
    b = 1
    for i in range(2, n + 1):
        temp = a + b
        a = b
        b = temp
    return b
''',
        "tests": [(0, None, 0), (1, None, 1), (10, None, 55)]
    },
    {
        "id": "HE_023", "name": "is_prime",
        "python": '''
def is_prime(n):
    if n < 2:
        return False
    i = 2
    while i * i <= n:
        if n % i == 0:
            return False
        i = i + 1
    return True
''',
        "tests": [(7, None, True), (4, None, False), (1, None, False), (13, None, True)]
    },
    {
        "id": "HE_024", "name": "insertion_sort",
        "python": '''
def insertion_sort(arr):
    for i in range(1, len(arr)):
        key = arr[i]
        j = i - 1
        while j >= 0 and arr[j] > key:
            arr[j + 1] = arr[j]
            j = j - 1
        arr[j + 1] = key
    return arr
''',
        "tests": [([5, 3, 1, 4, 2], None, [1, 2, 3, 4, 5])]
    },
    {
        "id": "HE_025", "name": "two_sum_indices",
        "python": '''
def two_sum_indices(nums, target):
    for i in range(len(nums)):
        for j in range(i + 1, len(nums)):
            if nums[i] + nums[j] == target:
                return [i, j]
    return []
''',
        "tests": [([2, 7, 11, 15], 9, [0, 1]), ([3, 2, 4], 6, [1, 2])]
    },
    {
        "id": "HE_026", "name": "string_reverse",
        "python": '''
def string_reverse(s):
    result = ""
    for i in range(len(s) - 1, -1, -1):
        result = result + s[i]
    return result
''',
        "tests": [("hello", None, "olleh"), ("", None, "")]
    },
    {
        "id": "HE_027", "name": "count_char",
        "python": '''
def count_char(s, c):
    count = 0
    for ch in s:
        if ch == c:
            count = count + 1
    return count
''',
        "tests": [("hello", "l", 2), ("banana", "a", 3)]
    },
    {
        "id": "HE_028", "name": "array_product",
        "python": '''
def array_product(arr):
    result = 1
    for x in arr:
        result = result * x
    return result
''',
        "tests": [([1, 2, 3, 4], None, 24), ([5], None, 5)]
    },
    {
        "id": "HE_029", "name": "linear_search",
        "python": '''
def linear_search(arr, target):
    for i in range(len(arr)):
        if arr[i] == target:
            return i
    return -1
''',
        "tests": [([10, 20, 30, 40], 30, 2), ([1, 2, 3], 5, -1)]
    },
    {
        "id": "HE_030", "name": "selection_sort",
        "python": '''
def selection_sort(arr):
    n = len(arr)
    for i in range(n):
        min_idx = i
        for j in range(i + 1, n):
            if arr[j] < arr[min_idx]:
                min_idx = j
        temp = arr[i]
        arr[i] = arr[min_idx]
        arr[min_idx] = temp
    return arr
''',
        "tests": [([64, 25, 12, 22, 11], None, [11, 12, 22, 25, 64])]
    },
]
