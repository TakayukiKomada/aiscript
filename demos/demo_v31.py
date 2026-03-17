"""Demo: AISCRIPT v3.1 features — type hints, declare, pipe operator."""
import sys
sys.path.insert(0, '.')
from src import run

print("=" * 60)
print("AISCRIPT v3.1 — Feature Demo")
print("=" * 60)

# ─── 1. Type Hints ───
print("\n[1] Type Hints — $add(a:int, b:int)->int")
run("""
$add(a:int, b:int)->int{ ^a + b }
!(add(3, 4))
""")

# ─── 2. Type Hints + Contracts (full spec) ───
print("\n[2] Full Specification — type hints + contracts")
run("""
$clamp(x:int, lo:int, hi:int)->int
  requires(lo <= hi)
  ensures(inrange(result, lo, hi))
{
  ?(x < lo){ ^lo }:(x > hi){ ^hi }:{ ^x }
}
!(clamp(-5, 0, 100))
!(clamp(50, 0, 100))
!(clamp(200, 0, 100))
""")

# ─── 3. Declare (spec-only) ───
print("\n[3] Declare — specification before implementation")
run("""
; Declare the spec first (no body)
declare $sort(a:array)->array requires(nonempty(a)) ensures(sorted(result))

; Then implement it
$sort(a:array)->array requires(nonempty(a)) ensures(sorted(result)){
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
""")

# ─── 4. Pipe Operator ───
print("\n[4] Pipe Operator — flat data flow")
run("""
$double(x:int)->int{ ^x * 2 }
$inc(x:int)->int{ ^x + 1 }
$square(x:int)->int{ ^x * x }

; Without pipe: square(inc(double(3)))
; With pipe:    3 |> double |> inc |> square
!(3 |> double |> inc |> square)
""")

# ─── 5. Pipe with Lambda ───
print("\n[5] Pipe + Lambda — inline transforms")
run("""
!(10 |> \\(x)->x*2 |> \\(x)->x+5 |> \\(x)->x*x)
""")  # ((10*2)+5)^2 = 25^2 = 625

# ─── 6. All three combined ───
print("\n[6] Combined — declare + type hints + pipe + contracts")
run("""
; Declare specs
declare $double(x:int)->int ensures(result == x * 2)
declare $negate(x:int)->int ensures(result == -x)

; Implement
$double(x:int)->int ensures(result == x * 2){ ^x * 2 }
$negate(x:int)->int ensures(result == -x){ ^0 - x }

; Use with pipe
!(5 |> double |> negate)
""")

print("\n" + "=" * 60)
print("All demos completed successfully!")
print("=" * 60)
