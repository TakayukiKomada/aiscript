"""Test AISCRIPT v3.3 features — Self-Spec + Clover triangular verification."""
import sys
sys.path.insert(0, '.')
from src import run, ContractViolation

passed = 0
failed = 0

def test(name, code, expected_output=None, should_fail=False, check_fn=None):
    global passed, failed
    try:
        ev = run(code, quiet=True)
        if should_fail:
            print(f"  FAIL {name}: expected error, got success")
            failed += 1
            return
        if check_fn is not None:
            if check_fn(ev):
                print(f"  OK   {name}")
                passed += 1
            else:
                print(f"  FAIL {name}: check_fn returned False")
                print(f"         output: {ev.output}")
                failed += 1
        elif expected_output is not None:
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
print("=== v3.3 desc() on Functions ===")
# ═══════════════════════════════════════

test("desc on function def",
     """$add(a:int, b:int)->int
  desc("Add two integers and return their sum")
  requires(typeof(a, "int"))
  ensures(typeof(result, "int"))
{ ^a + b }
!(add(3, 4))""", ["7"])

test("desc on declare",
     """declare $sort(a:array)->array
  desc("Sort an array in ascending order")
  requires(nonempty(a))
  ensures(sorted(result))
""",
     check_fn=lambda ev: "sort" in ev.fn_metadata and ev.fn_metadata["sort"]["desc"] == "Sort an array in ascending order")

test("desc is optional (backward compat)",
     """$mul(a, b){ ^a * b }
!(mul(3, 5))""", ["15"])

test("desc + guard combo",
     """$safe_sqrt(x:int)->int
  desc("Return square root approximation for non-negative integer")
  guard(x >= 0, -1)
  ensures(result >= -1)
{ ^x }
!(safe_sqrt(4))
!(safe_sqrt(-1))""", ["4", "-1"])


# ═══════════════════════════════════════
print("\n=== v3.3 Self-Spec (auto_spec) ===")
# ═══════════════════════════════════════

test("auto_spec generates sort contracts",
     """auto_spec $sort(arr:array)->array desc("Sort an array of numbers in ascending order")""",
     check_fn=lambda ev: (
         len(ev.auto_specs) == 1 and
         ev.auto_specs[0]["name"] == "sort" and
         any("sorted" in s for s in ev.auto_specs[0]["generated_ensures"])
     ))

test("auto_spec generates factorial contracts",
     """auto_spec $factorial(n:int)->int desc("Compute the factorial of a non-negative integer")""",
     check_fn=lambda ev: (
         len(ev.auto_specs) == 1 and
         any(">=" in s for s in ev.auto_specs[0]["generated_requires"])
     ))

test("auto_spec generates division contracts",
     """auto_spec $divide(a:int, b:int)->int desc("Divide a by b, integer division")""",
     check_fn=lambda ev: (
         len(ev.auto_specs) == 1 and
         any("!=" in s for s in ev.auto_specs[0]["generated_requires"])
     ))

test("auto_spec generates search contracts",
     """auto_spec $find(arr:array, target:int)->int desc("Find target in array, return index or -1")""",
     check_fn=lambda ev: (
         len(ev.auto_specs) == 1 and
         any(">=" in s for s in ev.auto_specs[0]["generated_ensures"])
     ))

test("auto_spec generates clamp contracts",
     """auto_spec $clamp(x:int, lo:int, hi:int)->int desc("Clamp x between lo and hi bounds")""",
     check_fn=lambda ev: (
         len(ev.auto_specs) == 1 and
         any("inrange" in s for s in ev.auto_specs[0]["generated_ensures"])
     ))

test("auto_spec generates abs contracts",
     """auto_spec $myabs(x:int)->int desc("Return the absolute value of x")""",
     check_fn=lambda ev: (
         len(ev.auto_specs) == 1 and
         any(">=" in s for s in ev.auto_specs[0]["generated_ensures"])
     ))

test("auto_spec generates fibonacci contracts",
     """auto_spec $fib(n:int)->int desc("Compute the nth Fibonacci number")""",
     check_fn=lambda ev: (
         len(ev.auto_specs) == 1 and
         any(">=" in s for s in ev.auto_specs[0]["generated_requires"])
     ))

test("auto_spec generates reverse contracts",
     """auto_spec $reverse(arr:array)->array desc("Reverse the elements of an array")""",
     check_fn=lambda ev: (
         len(ev.auto_specs) == 1 and
         # Should have length preservation and nonempty
         any("nonempty" in s for s in ev.auto_specs[0]["generated_requires"])
     ))

test("auto_spec generates count contracts",
     """auto_spec $count_pos(arr:array)->int desc("Count positive numbers in array")""",
     check_fn=lambda ev: (
         len(ev.auto_specs) == 1 and
         any(">=" in s for s in ev.auto_specs[0]["generated_ensures"])
     ))

test("auto_spec requires desc",
     """auto_spec $foo(x:int)->int""",
     should_fail=True)

# Self-Spec → Implement workflow
test("auto_spec then implement",
     """auto_spec $myabs(x:int)->int desc("Return the absolute value of x")
$myabs(x:int)->int ensures(result >= 0){
  ?(x < 0){ ^0 - x }:{ ^x }
}
!(myabs(-5))
!(myabs(3))""",
     check_fn=lambda ev: (
         len(ev.auto_specs) == 1 and
         "5" in ev.output and "3" in ev.output
     ))


# ═══════════════════════════════════════
print("\n=== v3.3 Clover Triangular Check ===")
# ═══════════════════════════════════════

test("clover pass — full triple (code + contracts + desc)",
     """$sort(a:array)->array
  desc("Sort an array of numbers in ascending order")
  requires(nonempty(a))
  ensures(sorted(result))
{
  n = #a
  @(i, 0..n){
    @(j, 0..n-1-i){
      ?(a[j] > a[j+1]){
        tmp = a[j]
        a[j] = a[j+1]
        a[j+1] = tmp
      }
    }
  }
  ^a
}
!(sort([5, 3, 1, 4, 2]))
clover(sort)""",
     check_fn=lambda ev: (
         len(ev.clover_results) == 1 and
         ev.clover_results[0]["all_pass"] == True
     ))

test("clover fail — no desc",
     """$add(a:int, b:int)->int
  requires(typeof(a, "int"))
  ensures(typeof(result, "int"))
{ ^a + b }
!(add(1,2))
clover(add)""",
     check_fn=lambda ev: (
         len(ev.clover_results) == 1 and
         ev.clover_results[0]["all_pass"] == False and
         ev.clover_results[0]["checks"]["contracts_to_desc"]["pass"] == False
     ))

test("clover fail — no contracts",
     """$mul(a, b)
  desc("Multiply two numbers")
{ ^a * b }
!(mul(3, 5))
clover(mul)""",
     check_fn=lambda ev: (
         len(ev.clover_results) == 1 and
         ev.clover_results[0]["all_pass"] == False and
         ev.clover_results[0]["checks"]["contracts_to_code"]["pass"] == False
     ))

test("clover pass — factorial with full spec",
     """$factorial(n:int)->int
  desc("Compute factorial of a non-negative integer")
  requires(n >= 0)
  ensures(result >= 1)
{
  ?(n <= 1){ ^1 }
  ^n * factorial(n - 1)
}
!(factorial(5))
clover(factorial)""",
     check_fn=lambda ev: (
         len(ev.clover_results) == 1 and
         ev.clover_results[0]["all_pass"] == True and
         "120" in ev.output
     ))

test("clover pass — safe_div with full spec",
     """$safe_div(a:int, b:int)->int
  desc("Divide a by b safely, b must not be zero")
  requires(b != 0)
  ensures(typeof(result, "int"))
{
  ^a // b
}
!(safe_div(10, 3))
clover(safe_div)""",
     check_fn=lambda ev: (
         len(ev.clover_results) == 1 and
         ev.clover_results[0]["all_pass"] == True
     ))

test("clover on declare-only",
     """declare $sort(a:array)->array
  desc("Sort array ascending")
  requires(nonempty(a))
  ensures(sorted(result))
clover(sort)""",
     check_fn=lambda ev: (
         len(ev.clover_results) == 1 and
         # code→contracts is None (no body), but contracts/desc checks should pass
         ev.clover_results[0]["checks"]["code_to_contracts"]["pass"] is None and
         ev.clover_results[0]["checks"]["contracts_to_desc"]["pass"] == True
     ))

test("clover unknown function",
     """clover(nonexistent)""",
     should_fail=True)


# ═══════════════════════════════════════
print("\n=== v3.3 Self-Spec + Clover Pipeline ===")
# ═══════════════════════════════════════

test("full pipeline: auto_spec → implement → clover",
     """auto_spec $myabs(x:int)->int desc("Return the absolute value of a number, result is always non-negative")

$myabs(x:int)->int
  desc("Return the absolute value of a number, result is always non-negative")
  ensures(result >= 0)
{
  ?(x < 0){ ^0 - x }:{ ^x }
}
!(myabs(-7))
!(myabs(3))
clover(myabs)""",
     check_fn=lambda ev: (
         len(ev.auto_specs) == 1 and
         len(ev.clover_results) == 1 and
         ev.clover_results[0]["all_pass"] == True and
         "7" in ev.output and "3" in ev.output
     ))

test("full pipeline: sort",
     """auto_spec $sort(arr:array)->array desc("Sort an array of numbers in ascending order")

$sort(arr:array)->array
  desc("Sort an array of numbers in ascending order")
  requires(nonempty(arr))
  ensures(sorted(result))
{
  n = #arr
  @(i, 0..n){
    @(j, 0..n-1-i){
      ?(arr[j] > arr[j+1]){
        tmp = arr[j]
        arr[j] = arr[j+1]
        arr[j+1] = tmp
      }
    }
  }
  ^arr
}
!(sort([9, 1, 5, 3]))
clover(sort)""",
     check_fn=lambda ev: (
         len(ev.auto_specs) >= 1 and
         len(ev.clover_results) >= 1 and
         ev.clover_results[-1]["all_pass"] == True and
         "[1,3,5,9]" in ev.output
     ))

test("full pipeline: clamp",
     """auto_spec $clamp(x:int, lo:int, hi:int)->int desc("Clamp x between lo and hi bounds")

$clamp(x:int, lo:int, hi:int)->int
  desc("Clamp x between lo and hi bounds")
  requires(lo <= hi)
  ensures(inrange(result, lo, hi))
{
  ?(x < lo){ ^lo }
  ?(x > hi){ ^hi }
  ^x
}
!(clamp(-5, 0, 100))
!(clamp(50, 0, 100))
!(clamp(200, 0, 100))
clover(clamp)""",
     check_fn=lambda ev: (
         len(ev.clover_results) >= 1 and
         ev.clover_results[-1]["all_pass"] == True and
         "0" in ev.output and "50" in ev.output and "100" in ev.output
     ))


# ═══════════════════════════════════════
print("\n=== Backward Compatibility ===")
# ═══════════════════════════════════════

test("old-style fn still works",
     "$add(a, b){ ^a + b }\n!(add(3, 4))", ["7"])

test("old-style declare still works",
     """declare $sort(a:array)->array requires(nonempty(a)) ensures(sorted(result))""",
     check_fn=lambda ev: "sort" in ev.fn_metadata)

test("old-style contracts still work",
     """$abs(x) requires(typeof(x, "int")){ ?(x < 0){ ^-x }:{ ^x } }
!(abs(-5))""", ["5"])

test("v3.2 features still work",
     """a=1
b=2
a<=>b
!(`a={a} b={b}`)""", ["a=2 b=1"])


# ═══════════════════════════════════════
print(f"\n{'='*50}")
print(f"Results: {passed} passed, {failed} failed, {passed+failed} total")
print(f"{'='*50}")
