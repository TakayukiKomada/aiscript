"""AISCRIPT v3.3 — Self-Spec + Clover Triangular Verification Demo

Demonstrates the two new features integrated from research:

1. Self-Spec (from Self-Spec, Agents4Science 2025):
   LLM generates the `declare` specification from a natural language `desc`,
   then implements code against that spec. The spec is the LLM's own creation,
   aligned with its distributional bias.

2. Clover Triangular Verification (from Clover, Stanford/SAIV 2024):
   Checks consistency among three components of every function:
   - Code (function body)
   - Contracts (requires/ensures annotations)
   - Desc (natural language docstring)
   6 directed checks ensure all three agree.
"""
import sys
sys.path.insert(0, '.')
from src import run

def section(title):
    print(f"\n{'═'*60}")
    print(f"  {title}")
    print(f"{'═'*60}")

def demo(title, code, explain=""):
    print(f"\n{'─'*55}")
    print(f"  {title}")
    if explain:
        print(f"  {explain}")
    print(f"{'─'*55}")
    print(f"  Code:")
    for line in code.strip().split('\n'):
        print(f"    {line}")
    print(f"  Output:")
    ev = run(code, quiet=True)
    for line in ev.output:
        print(f"    {line}")
    return ev


print("=" * 60)
print("  AISCRIPT v3.3 — Self-Spec + Clover Demo")
print("=" * 60)


# ═══════════════════════════════════════
section("1. desc() — Natural Language Docstring as First-Class")
# ═══════════════════════════════════════

demo("1a. Function with desc (the Clover 'docstring' component)",
"""$clamp(x:int, lo:int, hi:int)->int
  desc("Clamp x between lo and hi, ensuring result is within bounds")
  requires(lo <= hi)
  ensures(inrange(result, lo, hi))
{
  ?(x < lo){ ^lo }
  ?(x > hi){ ^hi }
  ^x
}
!(clamp(-5, 0, 100))
!(clamp(50, 0, 100))
!(clamp(200, 0, 100))""",
     "desc() adds a natural language docstring — the third vertex of the Clover triangle")

demo("1b. Declare with desc (spec-only, for LLM to implement)",
"""declare $binary_search(arr:array, target:int)->int
  desc("Find target in sorted array, return index or -1 if not found")
  requires(nonempty(arr))
  requires(sorted(arr))
  ensures(result >= -1)""",
     "declare + desc = complete spec for LLM code generation")


# ═══════════════════════════════════════
section("2. Self-Spec — LLM Generates Its Own Specifications")
# ═══════════════════════════════════════

demo("2a. auto_spec for sort",
"""auto_spec $sort(arr:array)->array desc("Sort an array of numbers in ascending order")""",
     "From desc alone, auto_spec generates requires(nonempty) + ensures(sorted)")

demo("2b. auto_spec for factorial",
"""auto_spec $factorial(n:int)->int desc("Compute the factorial of a non-negative integer")""",
     "Generates requires(n>=0) + ensures(result>=1)")

demo("2c. auto_spec for division",
"""auto_spec $safe_div(a:int, b:int)->int desc("Divide a by b, integer division")""",
     "Generates requires(b!=0) — the critical safety contract")

demo("2d. auto_spec for clamp",
"""auto_spec $clamp(x:int, lo:int, hi:int)->int desc("Clamp x between lo and hi bounds")""",
     "Generates ensures(inrange(result,lo,hi))")


# ═══════════════════════════════════════
section("3. Self-Spec → Implement Workflow")
# ═══════════════════════════════════════

demo("3a. Step 1: LLM generates spec, Step 2: LLM implements",
"""
; Step 1: LLM generates the spec from natural language
auto_spec $abs(x:int)->int desc("Return the absolute value, result is always non-negative")

; Step 2: LLM implements against the generated spec
$abs(x:int)->int
  desc("Return the absolute value, result is always non-negative")
  ensures(result >= 0)
{
  ?(x < 0){ ^0 - x }:{ ^x }
}

; Step 3: Use it
!(abs(-42))
!(abs(7))
""",
     "Two-stage workflow: auto_spec → implement. Spec guides the implementation.")


# ═══════════════════════════════════════
section("4. Clover Triangular Verification")
# ═══════════════════════════════════════

demo("4a. Full Clover pass — sort with code + contracts + desc",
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
     "All 6 checks pass: code↔contracts↔desc are consistent")

demo("4b. Clover catches missing desc",
"""$add(a:int, b:int)->int
  requires(typeof(a, "int"))
  ensures(typeof(result, "int"))
{ ^a + b }
!(add(1, 2))
clover(add)""",
     "FAIL: contracts exist, but no desc → incomplete triangle")

demo("4c. Clover catches missing contracts",
"""$mul(a, b)
  desc("Multiply two numbers and return the product")
{ ^a * b }
!(mul(3, 5))
clover(mul)""",
     "FAIL: desc exists, but no contracts → incomplete triangle")


# ═══════════════════════════════════════
section("5. Full Pipeline: auto_spec → implement → clover")
# ═══════════════════════════════════════

demo("5a. Complete workflow for factorial",
"""
; Phase 1: Self-Spec generates contracts from intent
auto_spec $factorial(n:int)->int desc("Compute factorial of a non-negative integer")

; Phase 2: Implement with full triple (code + contracts + desc)
$factorial(n:int)->int
  desc("Compute factorial of a non-negative integer")
  requires(n >= 0)
  ensures(result >= 1)
{
  ?(n <= 1){ ^1 }
  ^n * factorial(n - 1)
}

; Phase 3: Verify
!(factorial(5))
!(factorial(0))
clover(factorial)
""",
     "auto_spec → implement → clover: the complete intent-driven pipeline")

demo("5b. Complete workflow for binary search",
"""
; Self-Spec
auto_spec $bsearch(arr:array, target:int)->int
  desc("Find target in sorted array using binary search, return index or -1")

; Implement
$bsearch(arr:array, target:int)->int
  desc("Find target in sorted array using binary search, return index or -1")
  requires(nonempty(arr))
  ensures(result >= -1)
{
  lo = 0
  hi = #arr - 1
  ~(lo <= hi){
    m = (lo + hi) // 2
    ?(arr[m] == target){ ^m }
    ?(arr[m] < target){ lo = m + 1 }:{ hi = m - 1 }
  }
  ^-1
}

; Test
!(bsearch([1,3,5,7,9], 5))
!(bsearch([1,3,5,7,9], 4))
clover(bsearch)
""",
     "Binary search: from intent to verified implementation")


# ═══════════════════════════════════════
section("Summary")
# ═══════════════════════════════════════

print("""
  AISCRIPT v3.3 integrates two research insights:

  ┌─────────────────────────────────────────────────────┐
  │  Self-Spec (Agents4Science 2025)                    │
  │  "LLM generates its own specification language"     │
  │                                                     │
  │  auto_spec $fn(params) desc("intent")               │
  │  → generates requires/ensures from natural language  │
  │  → LLM implements against its own spec              │
  │  → spec aligned with model's distributional bias    │
  └─────────────────────────────────────────────────────┘

  ┌─────────────────────────────────────────────────────┐
  │  Clover (Stanford SAIV 2024)                        │
  │  "Triangular consistency among code/contracts/desc" │
  │                                                     │
  │       desc (natural language)                       │
  │        / \\                                          │
  │       /   \\                                         │
  │  contracts ── code (body)                           │
  │                                                     │
  │  clover(fn) checks all 6 directed edges             │
  │  → correctness reduced to consistency checking      │
  └─────────────────────────────────────────────────────┘

  The full pipeline:  intent → auto_spec → implement → clover

  "LLM writes the spec, LLM writes the code,
   language verifies they agree."
""")
