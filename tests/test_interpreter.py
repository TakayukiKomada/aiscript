"""Test AISCRIPT v3 interpreter — core features + contracts."""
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
            print(f"  FAIL {name}: expected contract violation, got success")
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
    except ContractViolation as e:
        if should_fail:
            print(f"  OK   {name} (contract violation caught: {e})")
            passed += 1
        else:
            print(f"  FAIL {name}: unexpected contract violation: {e}")
            failed += 1
    except Exception as e:
        if should_fail:
            print(f"  OK   {name} (error caught: {e})")
            passed += 1
        else:
            print(f"  FAIL {name}: {type(e).__name__}: {e}")
            failed += 1


print("=== v1 Core Features ===")

test("integer arithmetic", "!(1 + 2 * 3)", ["7"])
test("string concat", '!("hello" + " " + "world")', ["hello world"])
test("variable assign", "x = 42\n!(x)", ["42"])
test("boolean logic", "!(true & false)", ["false"])
test("comparison", "!(3 > 2)", ["true"])

test("function def + call",
     "$add(a, b){ ^a + b }\n!(add(3, 4))", ["7"])

test("if/else",
     'x = 10\n?(x > 5){\n!("big")\n}:{\n!("small")\n}', ["big"])

test("while loop",
     "x = 0\n~(x < 3){\n!(x)\nx = x + 1\n}", ["0", "1", "2"])

test("for loop",
     "@(i, [10, 20, 30]){\n!(i)\n}", ["10", "20", "30"])

test("array ops",
     "a = [1, 2, 3]\n!(#a)", ["3"])

test("map",
     '!(([1,2,3] >> (\\(x)->x*2)))', ["[2,4,6]"])

test("filter",
     '!(([1,2,3,4] << (\\(x)->x > 2)))', ["[3,4]"])

test("lambda",
     "$apply(f, x){ ^f(x) }\n!(apply(\\(n)->n*10, 5))", ["50"])

test("pattern match",
     'x = 2\n!(??x{\n1 -> "one"\n2 -> "two"\n_ -> "other"\n})', ["two"])

test("recursion (fibonacci)",
     "$fib(n){ ?(n < 2){ ^n }:{ ^fib(n-1) + fib(n-2) } }\n!(fib(10))", ["55"])

test("fizzbuzz-style",
     """$fb(n){ ?(n % 15 == 0){ ^"FizzBuzz" }:(n % 3 == 0){ ^"Fizz" }:(n % 5 == 0){ ^"Buzz" }:{ ^n } }
!(fb(15))
!(fb(3))
!(fb(5))
!(fb(7))""", ["FizzBuzz", "Fizz", "Buzz", "7"])


print("\n=== v3 Contract Features ===")

test("requires pass",
     '$abs(x) requires(typeof(x, "int")){ ?(x < 0){ ^-x }:{ ^x } }\n!(abs(-5))', ["5"])

test("requires fail - wrong type",
     '$abs(x) requires(typeof(x, "int")){ ?(x < 0){ ^-x }:{ ^x } }\n!(abs("hello"))',
     should_fail=True)

test("ensures pass - result check",
     '$double(x) ensures(result > x){ ^x * 2 }\n!(double(5))', ["10"])

test("ensures fail",
     '$halve(x) ensures(result > x){ ^x / 2 }\n!(halve(10))',
     should_fail=True)

test("sorted builtin",
     '!(sorted([1, 2, 3]))', ["true"])

test("sorted false",
     '!(sorted([3, 1, 2]))', ["false"])

test("nonempty builtin",
     '!(nonempty([1, 2]))', ["true"])

test("nonempty false",
     '!(nonempty([]))', ["false"])

test("inrange builtin",
     '!(inrange(5, 1, 10))', ["true"])

test("combined requires + ensures",
     """$safe_div(a, b) requires(b != 0) ensures(typeof(result, "int")){
^a // b
}
!(safe_div(10, 2))""", ["5"])

test("combined contract violation",
     """$safe_div(a, b) requires(b != 0){
^a / b
}
!(safe_div(10, 0))""", should_fail=True)


print(f"\n{'='*40}")
print(f"Results: {passed} passed, {failed} failed, {passed+failed} total")
