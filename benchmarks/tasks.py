"""
Token Budget Reallocation Benchmark
====================================
10 tasks × 4 conditions:
  A) Python (baseline)
  B) AISCRIPT syntax only (token-efficient, no contracts)
  C) Python + docstring contracts (requires/ensures in comments)
  D) AISCRIPT + native contracts (token-efficient + requires/ensures)

For each task, we measure:
  1. Token count (GPT-4o tokenizer via tiktoken)
  2. Semantic completeness (does it express the same logic?)
  3. Contract coverage (how many pre/post conditions?)
"""

# ═══════════════════════════════════════════════════════
# TASK 1: FizzBuzz (1..n)
# ═══════════════════════════════════════════════════════

TASKS = {}

TASKS["fizzbuzz"] = {
    "description": "Return FizzBuzz string for number n",

    "python": '''
def fizzbuzz(n):
    if n % 15 == 0:
        return "FizzBuzz"
    elif n % 3 == 0:
        return "Fizz"
    elif n % 5 == 0:
        return "Buzz"
    else:
        return str(n)
''',

    "aiscript": '''$fb(n){
?(n%15==0){^"FizzBuzz"}:(n%3==0){^"Fizz"}:(n%5==0){^"Buzz"}:{^n}
}''',

    "python_contract": '''
def fizzbuzz(n):
    """
    Requires: isinstance(n, int) and n > 0
    Ensures: isinstance(result, str)
    Ensures: result in ["Fizz","Buzz","FizzBuzz"] or result.isdigit()
    """
    if n % 15 == 0:
        return "FizzBuzz"
    elif n % 3 == 0:
        return "Fizz"
    elif n % 5 == 0:
        return "Buzz"
    else:
        return str(n)
''',

    "aiscript_contract": '''$fb(n) requires(typeof(n,"int")) requires(n>0) ensures(typeof(result,"str")){
?(n%15==0){^"FizzBuzz"}:(n%3==0){^"Fizz"}:(n%5==0){^"Buzz"}:{^n}
}''',
}

# ═══════════════════════════════════════════════════════
# TASK 2: Binary Search
# ═══════════════════════════════════════════════════════

TASKS["binary_search"] = {
    "description": "Binary search in sorted array, return index or -1",

    "python": '''
def binary_search(arr, target):
    lo = 0
    hi = len(arr) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if arr[mid] == target:
            return mid
        elif arr[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1
''',

    "aiscript": '''$bsearch(arr,t){
lo=0
hi=#arr-1
~(lo<=hi){
m=(lo+hi)/2
?(arr[m]==t){^m}:(arr[m]<t){lo=m+1}:{hi=m-1}
}
^-1
}''',

    "python_contract": '''
def binary_search(arr, target):
    """
    Requires: isinstance(arr, list) and len(arr) > 0
    Requires: arr == sorted(arr)
    Ensures: result == -1 or (0 <= result < len(arr) and arr[result] == target)
    """
    lo = 0
    hi = len(arr) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if arr[mid] == target:
            return mid
        elif arr[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1
''',

    "aiscript_contract": '''$bsearch(arr,t) requires(nonempty(arr)) requires(sorted(arr)) ensures(result==-1|inrange(result,0,#arr-1)){
lo=0
hi=#arr-1
~(lo<=hi){
m=(lo+hi)/2
?(arr[m]==t){^m}:(arr[m]<t){lo=m+1}:{hi=m-1}
}
^-1
}''',
}

# ═══════════════════════════════════════════════════════
# TASK 3: Fibonacci (recursive)
# ═══════════════════════════════════════════════════════

TASKS["fibonacci"] = {
    "description": "Return nth Fibonacci number",

    "python": '''
def fibonacci(n):
    if n < 2:
        return n
    return fibonacci(n - 1) + fibonacci(n - 2)
''',

    "aiscript": '''$fib(n){
?(n<2){^n}:{^fib(n-1)+fib(n-2)}
}''',

    "python_contract": '''
def fibonacci(n):
    """
    Requires: isinstance(n, int)
    Requires: n >= 0
    Ensures: isinstance(result, int) and result >= 0
    """
    if n < 2:
        return n
    return fibonacci(n - 1) + fibonacci(n - 2)
''',

    "aiscript_contract": '''$fib(n) requires(typeof(n,"int")) requires(n>=0) ensures(result>=0){
?(n<2){^n}:{^fib(n-1)+fib(n-2)}
}''',
}

# ═══════════════════════════════════════════════════════
# TASK 4: Bubble Sort
# ═══════════════════════════════════════════════════════

TASKS["bubble_sort"] = {
    "description": "Sort array in-place using bubble sort",

    "python": '''
def bubble_sort(arr):
    n = len(arr)
    for i in range(n):
        for j in range(0, n - i - 1):
            if arr[j] > arr[j + 1]:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
    return arr
''',

    "aiscript": '''$bsort(a){
n=#a
@(i,0..n){
@(j,0..(n-i-1)){
?(a[j]>a[j+1]){
t=a[j]
a[j]=a[j+1]
a[j+1]=t
}
}
}
^a
}''',

    "python_contract": '''
def bubble_sort(arr):
    """
    Requires: isinstance(arr, list) and len(arr) > 0
    Ensures: arr == sorted(arr)
    """
    n = len(arr)
    for i in range(n):
        for j in range(0, n - i - 1):
            if arr[j] > arr[j + 1]:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
    return arr
''',

    "aiscript_contract": '''$bsort(a) requires(nonempty(a)) ensures(sorted(result)){
n=#a
@(i,0..n){
@(j,0..(n-i-1)){
?(a[j]>a[j+1]){
t=a[j]
a[j]=a[j+1]
a[j+1]=t
}
}
}
^a
}''',
}

# ═══════════════════════════════════════════════════════
# TASK 5: Factorial
# ═══════════════════════════════════════════════════════

TASKS["factorial"] = {
    "description": "Return n factorial",

    "python": '''
def factorial(n):
    if n <= 1:
        return 1
    return n * factorial(n - 1)
''',

    "aiscript": '''$fact(n){
?(n<=1){^1}:{^n*fact(n-1)}
}''',

    "python_contract": '''
def factorial(n):
    """
    Requires: isinstance(n, int)
    Requires: n >= 0
    Ensures: isinstance(result, int) and result >= 1
    """
    if n <= 1:
        return 1
    return n * factorial(n - 1)
''',

    "aiscript_contract": '''$fact(n) requires(typeof(n,"int")) requires(n>=0) ensures(result>=1){
?(n<=1){^1}:{^n*fact(n-1)}
}''',
}

# ═══════════════════════════════════════════════════════
# TASK 6: Max element
# ═══════════════════════════════════════════════════════

TASKS["max_element"] = {
    "description": "Find maximum element in array",

    "python": '''
def max_element(arr):
    if len(arr) == 0:
        return None
    m = arr[0]
    for i in range(1, len(arr)):
        if arr[i] > m:
            m = arr[i]
    return m
''',

    "aiscript": '''$mx(a){
?(#a==0){^_}
m=a[0]
@(i,1..#a){
?(a[i]>m){m=a[i]}
}
^m
}''',

    "python_contract": '''
def max_element(arr):
    """
    Requires: isinstance(arr, list) and len(arr) > 0
    Ensures: result >= max(arr) if arr else result is None
    """
    if len(arr) == 0:
        return None
    m = arr[0]
    for i in range(1, len(arr)):
        if arr[i] > m:
            m = arr[i]
    return m
''',

    "aiscript_contract": '''$mx(a) requires(nonempty(a)) ensures(result>=a[0]){
m=a[0]
@(i,1..#a){
?(a[i]>m){m=a[i]}
}
^m
}''',
}

# ═══════════════════════════════════════════════════════
# TASK 7: Is Palindrome
# ═══════════════════════════════════════════════════════

TASKS["is_palindrome"] = {
    "description": "Check if string is palindrome",

    "python": '''
def is_palindrome(s):
    n = len(s)
    for i in range(n // 2):
        if s[i] != s[n - 1 - i]:
            return False
    return True
''',

    "aiscript": '''$ispal(s){
n=#s
@(i,0..n/2){
?(s[i]!=s[n-1-i]){^false}
}
^true
}''',

    "python_contract": '''
def is_palindrome(s):
    """
    Requires: isinstance(s, str)
    Ensures: isinstance(result, bool)
    """
    n = len(s)
    for i in range(n // 2):
        if s[i] != s[n - 1 - i]:
            return False
    return True
''',

    "aiscript_contract": '''$ispal(s) requires(typeof(s,"str")) ensures(typeof(result,"bool")){
n=#s
@(i,0..n/2){
?(s[i]!=s[n-1-i]){^false}
}
^true
}''',
}

# ═══════════════════════════════════════════════════════
# TASK 8: Sum of array
# ═══════════════════════════════════════════════════════

TASKS["sum_array"] = {
    "description": "Sum all elements in array",

    "python": '''
def sum_array(arr):
    total = 0
    for x in arr:
        total = total + x
    return total
''',

    "aiscript": '''$sum(a){
t=0
@(x,a){t=t+x}
^t
}''',

    "python_contract": '''
def sum_array(arr):
    """
    Requires: isinstance(arr, list) and all(isinstance(x, (int, float)) for x in arr)
    Ensures: isinstance(result, (int, float))
    """
    total = 0
    for x in arr:
        total = total + x
    return total
''',

    "aiscript_contract": '''$sum(a) requires(nonempty(a)) ensures(typeof(result,"int")){
t=0
@(x,a){t=t+x}
^t
}''',
}

# ═══════════════════════════════════════════════════════
# TASK 9: Reverse array
# ═══════════════════════════════════════════════════════

TASKS["reverse_array"] = {
    "description": "Reverse an array",

    "python": '''
def reverse_array(arr):
    result = []
    for i in range(len(arr) - 1, -1, -1):
        result.append(arr[i])
    return result
''',

    "aiscript": '''$rev(a){
r=[]
@(i,0..#a){
r=r++[a[#a-1-i]]
}
^r
}''',

    "python_contract": '''
def reverse_array(arr):
    """
    Requires: isinstance(arr, list)
    Ensures: len(result) == len(arr)
    """
    result = []
    for i in range(len(arr) - 1, -1, -1):
        result.append(arr[i])
    return result
''',

    "aiscript_contract": '''$rev(a) requires(nonempty(a)) ensures(#result==#a){
r=[]
@(i,0..#a){
r=r++[a[#a-1-i]]
}
^r
}''',
}

# ═══════════════════════════════════════════════════════
# TASK 10: GCD (Euclidean algorithm)
# ═══════════════════════════════════════════════════════

TASKS["gcd"] = {
    "description": "Greatest common divisor using Euclidean algorithm",

    "python": '''
def gcd(a, b):
    while b != 0:
        temp = b
        b = a % b
        a = temp
    return a
''',

    "aiscript": '''$gcd(a,b){
~(b!=0){
t=b
b=a%b
a=t
}
^a
}''',

    "python_contract": '''
def gcd(a, b):
    """
    Requires: isinstance(a, int)
    Requires: a > 0
    Ensures: isinstance(result, int) and result > 0
    """
    while b != 0:
        temp = b
        b = a % b
        a = temp
    return a
''',

    "aiscript_contract": '''$gcd(a,b) requires(typeof(a,"int")) requires(a>0) ensures(result>0){
~(b!=0){
t=b
b=a%b
a=t
}
^a
}''',
}
