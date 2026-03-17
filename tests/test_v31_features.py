"""Test AISCRIPT v3.1 features — type hints, declare, pipe operator."""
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
print("=== Type Hints: Basic ===")
# ═══════════════════════════════════════

test("typed params - int pass",
     '$add(a:int, b:int){ ^a + b }\n!(add(3, 4))', ["7"])

test("typed params - int fail",
     '$add(a:int, b:int){ ^a + b }\n!(add(3, "hello"))',
     should_fail=True)

test("typed params - str pass",
     '$greet(name:str){ ^"hello " + name }\n!(greet("world"))', ["hello world"])

test("typed params - str fail",
     '$greet(name:str){ ^"hello " + name }\n!(greet(42))',
     should_fail=True)

test("typed params - array pass",
     '$first(a:array){ ^a[0] }\n!(first([10, 20]))', ["10"])

test("typed params - array fail",
     '$first(a:array){ ^a[0] }\n!(first(42))',
     should_fail=True)

test("typed params - bool pass",
     '$negate(b:bool){ ?(b){ ^false }:{ ^true } }\n!(negate(true))', ["false"])

test("mixed typed and untyped params",
     '$add(a:int, b){ ^a + b }\n!(add(3, 4))', ["7"])


# ═══════════════════════════════════════
print("\n=== Type Hints: Return Type ===")
# ═══════════════════════════════════════

test("return type - int pass",
     '$double(x:int)->int{ ^x * 2 }\n!(double(5))', ["10"])

test("return type - int fail (returns float)",
     '$half(x:int)->int{ ^x / 2 }\n!(half(5))',
     should_fail=True)  # / returns float

test("return type - str pass",
     '$to_s(x)->str{ ^"val" }\n!(to_s(5))', ["val"])

test("return type - array pass",
     '$wrap(x)->array{ ^[x] }\n!(wrap(42))', ["[42]"])

test("return type - float accepts int",
     '$to_f(x)->float{ ^x }\n!(to_f(5))', ["5"])  # int is subtype of float


# ═══════════════════════════════════════
print("\n=== Type Hints + Contracts ===")
# ═══════════════════════════════════════

test("type hints with requires/ensures",
     """$safe_div(a:int, b:int)->int requires(b != 0) ensures(typeof(result, "int")){
^a // b
}
!(safe_div(10, 2))""", ["5"])

test("type hints catch before requires",
     """$safe_div(a:int, b:int)->int requires(b != 0){
^a // b
}
!(safe_div("ten", 2))""",
     should_fail=True)  # type hint fires before requires

test("full spec: type + contract",
     """$clamp(x:int, lo:int, hi:int)->int requires(lo <= hi) ensures(inrange(result, lo, hi)){
?(x < lo){ ^lo }:(x > hi){ ^hi }:{ ^x }
}
!(clamp(5, 0, 10))
!(clamp(-3, 0, 10))
!(clamp(15, 0, 10))""", ["5", "0", "10"])


# ═══════════════════════════════════════
print("\n=== Declare Keyword ===")
# ═══════════════════════════════════════

test("declare basic - registers in env",
     """declare $sort(a:array)->array requires(nonempty(a)) ensures(sorted(result))
!(sort)""", ["<declare sort>"])

test("declare - calling raises error",
     """declare $sort(a:array)->array requires(nonempty(a)) ensures(sorted(result))
!(sort([3,1,2]))""",
     should_fail=True)

test("declare then implement",
     """declare $dbl(x:int)->int ensures(result == x * 2)
$dbl(x:int)->int ensures(result == x * 2){ ^x * 2 }
!(dbl(5))""", ["10"])

test("declare with multiple contracts",
     """declare $bsearch(arr:array, target:int)->int requires(nonempty(arr)) requires(sorted(arr)) ensures(result >= -1)
$bsearch(arr:array, target:int)->int requires(nonempty(arr)) requires(sorted(arr)) ensures(result >= -1){
lo = 0
hi = #arr - 1
~(lo <= hi){
m = (lo + hi) // 2
?(arr[m] == target){ ^m }:(arr[m] < target){ lo = m + 1 }:{ hi = m - 1 }
}
^-1
}
!(bsearch([1,2,3,4,5], 3))""", ["2"])


# ═══════════════════════════════════════
print("\n=== Pipe Operator ===")
# ═══════════════════════════════════════

test("pipe basic",
     '$double(x){ ^x * 2 }\n!(5 |> double)', ["10"])

test("pipe chain",
     '$double(x){ ^x * 2 }\n$inc(x){ ^x + 1 }\n!(5 |> double |> inc)', ["11"])

test("pipe with lambda",
     '!(10 |> \\(x)->x*3)', ["30"])

test("pipe chain with lambda",
     '!(5 |> \\(x)->x*2 |> \\(x)->x+1)', ["11"])

test("pipe with typed function",
     '$double(x:int)->int{ ^x * 2 }\n!(5 |> double)', ["10"])

test("pipe preserves type checking",
     '$double(x:int)->int{ ^x * 2 }\n!("hello" |> double)',
     should_fail=True)

test("pipe with array function",
     '$sum(a){ t = 0\n@(x, a){ t = t + x }\n^t }\n!([1,2,3] |> sum)', ["6"])

test("pipe replaces nested calls",
     """$double(x){ ^x * 2 }
$inc(x){ ^x + 1 }
$square(x){ ^x * x }
!(3 |> double |> inc |> square)""", ["49"])  # square(inc(double(3))) = square(inc(6)) = square(7) = 49


# ═══════════════════════════════════════
print("\n=== Backward Compatibility ===")
# ═══════════════════════════════════════

test("old-style untyped params still work",
     '$add(a, b){ ^a + b }\n!(add(3, 4))', ["7"])

test("old-style contracts still work",
     '$abs(x) requires(typeof(x, "int")){ ?(x < 0){ ^-x }:{ ^x } }\n!(abs(-5))', ["5"])

test("or operator still works (| not |>)",
     '!(true | false)', ["true"])


print(f"\n{'='*50}")
print(f"Results: {passed} passed, {failed} failed, {passed+failed} total")
