"""Test AISCRIPT v3.2 features — Semantic Shorthand Layer.

Inspired by Token Sugar (arXiv:2512.08266): frequent verbose code patterns
are replaced with token-efficient shorthands built into the language grammar.

v3.2 Shorthands:
  <=>      swap two variables
  <+       array push (append)
  +=>      accumulate (sum)
  guard    early-return guard clause
  ?=       conditional assign
  `...`    string interpolation
  min/max  builtin functions
  abs      builtin function
  str      builtin conversion
"""
import sys
sys.path.insert(0, '.')
from src import run, ContractViolation

passed = 0
failed = 0

def test(name, code, expected_output=None, should_fail=False):
    global passed, failed
    try:
        ev = run(code, quiet=True)
        if should_fail:
            print(f"  FAIL {name}: expected error, got success")
            failed += 1
            return
        if expected_output is not None:
            actual = ev.output
            if actual == expected_output:
                print(f"  OK   {name}")
                passed += 1
            else:
                print(f"  FAIL {name}: expected {expected_output}, got {actual}")
                failed += 1
        else:
            print(f"  OK   {name}")
            passed += 1
    except (ContractViolation, RuntimeError, SyntaxError) as e:
        if should_fail:
            print(f"  OK   {name} (error caught: {e})")
            passed += 1
        else:
            print(f"  FAIL {name}: {type(e).__name__}: {e}")
            failed += 1


# ═══════════════════════════════════════
print("=== Swap Operator (<=>)  ===")
# ═══════════════════════════════════════

test("swap basic",
     'a = 1\nb = 2\na <=> b\n!(a)\n!(b)', ["2", "1"])

test("swap strings",
     'x = "hello"\ny = "world"\nx <=> y\n!(x)\n!(y)', ["world", "hello"])

test("swap in bubble sort context",
     """arr = [3, 1, 2]
?(arr[0] > arr[1]){ tmp = arr[0] }
a = arr[0]
b = arr[1]
a <=> b
arr[0] = a
arr[1] = b
!(arr[0])
!(arr[1])""", ["1", "3"])

test("swap undefined var",
     'a = 1\na <=> b', should_fail=True)


# ═══════════════════════════════════════
print("\n=== Array Push (<+) ===")
# ═══════════════════════════════════════

test("push basic",
     'arr = [1, 2, 3]\narr <+ 4\n!(arr)', ["[1,2,3,4]"])

test("push multiple",
     'arr = []\narr <+ 10\narr <+ 20\narr <+ 30\n!(arr)', ["[10,20,30]"])

test("push string",
     'arr = ["a", "b"]\narr <+ "c"\n!(arr)', ['[a,b,c]'])

test("push non-array fails",
     'x = 5\nx <+ 3', should_fail=True)


# ═══════════════════════════════════════
print("\n=== Accumulate (+=>)  ===")
# ═══════════════════════════════════════

test("accumulate sum",
     '!(([1, 2, 3, 4, 5] +=> 0))', ["15"])

test("accumulate with init value",
     '!(([10, 20, 30] +=> 100))', ["160"])

test("accumulate float",
     '!(([1.5, 2.5, 3.0] +=> 0.0))', ["7.0"])

test("accumulate empty",
     '!((([] +=> 0)))', ["0"])

test("accumulate strings",
     '!((["hello", " ", "world"] +=> ""))', ["hello world"])

test("accumulate non-array fails",
     '!(5 +=> 0)', should_fail=True)


# ═══════════════════════════════════════
print("\n=== Guard Clause ===")
# ═══════════════════════════════════════

test("guard in function - pass",
     '$safe_sqrt(x) guard(x >= 0, -1) { ^x }  !(safe_sqrt(4))', ["4"])

test("guard in function - fail",
     '$safe_sqrt(x) guard(x >= 0, -1) { ^x }  !(safe_sqrt(-1))', ["-1"])

test("guard with contracts",
     """$divide(a:int, b:int)->int
  guard(b != 0, 0)
  requires(typeof(a, "int"))
{
  ^a // b
}
!(divide(10, 2))
!(divide(10, 0))""", ["5", "0"])

test("multiple guards",
     """$process(x)
  guard(x >= 0, "negative")
  guard(x <= 100, "too big")
{
  ^x * 2
}
!(process(5))
!(process(-1))
!(process(200))""", ["10", "negative", "too big"])

test("standalone guard in function body",
     """$check(x){
  guard(x > 0, 0)
  ^x * 10
}
!(check(5))
!(check(-3))""", ["50", "0"])


# ═══════════════════════════════════════
print("\n=== Conditional Assign (?=) ===")
# ═══════════════════════════════════════

test("condassign truthy",
     'x ?= 42, 0\n!(x)', ["42"])

test("condassign falsy - uses default",
     'x ?= 0, 99\n!(x)', ["99"])

test("condassign null - uses default",
     'x ?= _, 10\n!(x)', ["10"])

test("condassign false - uses default",
     'x ?= false, true\n!(x)', ["true"])

test("condassign string",
     'name ?= "Taka", "anonymous"\n!(name)', ["Taka"])

test("condassign empty string - uses default",
     'name ?= "", "anonymous"\n!(name)', ["anonymous"])


# ═══════════════════════════════════════
print("\n=== String Interpolation (`...`) ===")
# ═══════════════════════════════════════

test("interpolation basic",
     'name = "world"\n!(`hello {name}`)', ["hello world"])

test("interpolation with int",
     'x = 42\n!(`answer is {x}`)', ["answer is 42"])

test("interpolation multiple",
     'a = "foo"\nb = 123\n!(`{a} = {b}`)', ["foo = 123"])

test("interpolation with expression",
     'x = 5\n!(`result: {x + 3}`)', ["result: 8"])

test("interpolation nested function",
     '$double(x){ ^x * 2 }\n!(`doubled: {double(5)}`)', ["doubled: 10"])

test("interpolation empty parts",
     '!(`plain text`)', ["plain text"])

test("interpolation array",
     'arr = [1, 2, 3]\n!(`arr = {arr}`)', ["arr = [1,2,3]"])


# ═══════════════════════════════════════
print("\n=== Builtin min/max/abs/str ===")
# ═══════════════════════════════════════

test("min two ints",
     '!(min(3, 7))', ["3"])

test("min two - second smaller",
     '!(min(10, 2))', ["2"])

test("max two ints",
     '!(max(3, 7))', ["7"])

test("max two floats",
     '!(max(1.5, 2.5))', ["2.5"])

test("min array",
     '!(min([5, 3, 8, 1, 4]))', ["1"])

test("max array",
     '!(max([5, 3, 8, 1, 4]))', ["8"])

test("abs positive",
     '!(abs(5))', ["5"])

test("abs negative",
     '!(abs(-5))', ["5"])

test("abs float",
     '!(abs(-3.14))', ["3.14"])

test("str conversion int",
     '!(str(42))', ["42"])

test("str conversion bool",
     '!(str(true))', ["true"])

test("min/max user-defined shadows builtin",
     '$min(a, b){ ^a }  !(min(3, 7))', ["3"])


# ═══════════════════════════════════════
print("\n=== Combined Semantic Shorthands ===")
# ═══════════════════════════════════════

test("push + accumulate",
     """arr = [1, 2, 3]
arr <+ 4
arr <+ 5
!(arr +=> 0)""", ["15"])

test("guard + interpolation",
     """$greet(name)
  guard(name != "", "hello stranger")
{
  ^`hello {name}`
}
!(greet("Taka"))
!(greet(""))""", ["hello Taka", "hello stranger"])

test("min/max in guard",
     """$clamp(x, lo, hi)
  guard(lo <= hi, -1)
{
  ^min(max(x, lo), hi)
}
!(clamp(5, 0, 10))
!(clamp(-3, 0, 10))
!(clamp(15, 0, 10))""", ["5", "0", "10"])

test("swap + accumulate in sort",
     """$sum(arr){ ^arr +=> 0 }
arr = [3, 1, 2]
; manual selection sort first pair
?(arr[0] > arr[1]){
  a = arr[0]
  b = arr[1]
  a <=> b
  arr[0] = a
  arr[1] = b
}
!(sum(arr))""", ["6"])

test("condassign + interpolation",
     """val ?= _, "default"
!(`value is {val}`)""", ["value is default"])

test("all features in one function",
     """$process(data:array)->str
  guard(#data > 0, "empty")
{
  lo = min(data)
  hi = max(data)
  total = data +=> 0
  ^`sum={total} min={lo} max={hi}`
}
!(process([3, 1, 4, 1, 5]))
!(process([]))""", ["sum=14 min=1 max=5", "empty"])


# ═══════════════════════════════════════
print("\n=== Backward Compatibility ===")
# ═══════════════════════════════════════

test("old reduce still works",
     '!([1,2,3,4,5] <+> (\\(a,b)->a+b, 0))', ["15"])

test("old concat still works",
     '!([1,2] ++ [3,4])', ["[1,2,3,4]"])

test("old string concat still works",
     '!("hello" + " " + "world")', ["hello world"])

test("pipe still works with new builtins",
     '$double(x){ ^x * 2 }  !(5 |> double)', ["10"])


print(f"\n{'='*50}")
print(f"Results: {passed} passed, {failed} failed, {passed+failed} total")
