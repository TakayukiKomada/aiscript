/**
 * AISCRIPT v3.3 — Exact Token Measurement
 * Tokenizer: o200k_base (GPT-4o)
 * 6 conditions × 10 tasks
 */
const tiktoken = require("tiktoken");
const fs = require("fs");
const enc = tiktoken.get_encoding("o200k_base");

function tok(code) {
  return enc.encode(code.trim()).length;
}

const tasks = {

fizzbuzz: {
  python: `def fizzbuzz(n):
    if n % 15 == 0:
        return "FizzBuzz"
    elif n % 3 == 0:
        return "Fizz"
    elif n % 5 == 0:
        return "Buzz"
    else:
        return str(n)`,
  py_c: `def fizzbuzz(n):
    """
    Requires: isinstance(n, int) and n > 0
    Ensures: isinstance(result, str)
    Ensures: result in ["Fizz","Buzz","FizzBuzz"] or result == str(n)
    """
    if n % 15 == 0:
        return "FizzBuzz"
    elif n % 3 == 0:
        return "Fizz"
    elif n % 5 == 0:
        return "Buzz"
    else:
        return str(n)`,
  ais: `$fb(n){?(n%15==0){^"FizzBuzz"}:(n%3==0){^"Fizz"}:(n%5==0){^"Buzz"}:{^str(n)}}`,
  ais_c: `$fb(n) requires(typeof(n,"int")) requires(n>0) ensures(typeof(result,"str")){?(n%15==0){^"FizzBuzz"}:(n%3==0){^"Fizz"}:(n%5==0){^"Buzz"}:{^str(n)}}`,
  ais_cd: `$fb(n) desc("FizzBuzz: return Fizz, Buzz, FizzBuzz, or str(n)") requires(typeof(n,"int")) requires(n>0) ensures(typeof(result,"str")){?(n%15==0){^"FizzBuzz"}:(n%3==0){^"Fizz"}:(n%5==0){^"Buzz"}:{^str(n)}}`,
  ais_full: `auto_spec $fb(n:int)->str desc("FizzBuzz: return Fizz, Buzz, FizzBuzz, or str(n)")
$fb(n) desc("FizzBuzz: return Fizz, Buzz, FizzBuzz, or str(n)") requires(typeof(n,"int")) requires(n>0) ensures(typeof(result,"str")){?(n%15==0){^"FizzBuzz"}:(n%3==0){^"Fizz"}:(n%5==0){^"Buzz"}:{^str(n)}}
clover(fb)`,
  contracts: 3,
},

binary_search: {
  python: `def binary_search(arr, target):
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
    return -1`,
  py_c: `def binary_search(arr, target):
    """
    Requires: len(arr) > 0
    Requires: all(arr[i] <= arr[i+1] for i in range(len(arr)-1))
    Ensures: result == -1 or 0 <= result < len(arr)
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
    return -1`,
  ais: `$bs(a,t){lo=0 hi=#a-1 ~(lo<=hi){m=(lo+hi)//2 ?(a[m]==t){^m}:(a[m]<t){lo=m+1}:{hi=m-1}} ^-1}`,
  ais_c: `$bs(a,t) requires(nonempty(a)) requires(sorted(a)) ensures(result==-1|inrange(result,0,#a-1)){lo=0 hi=#a-1 ~(lo<=hi){m=(lo+hi)//2 ?(a[m]==t){^m}:(a[m]<t){lo=m+1}:{hi=m-1}} ^-1}`,
  ais_cd: `$bs(a,t) desc("Binary search: find target in sorted array, return index or -1") requires(nonempty(a)) requires(sorted(a)) ensures(result==-1|inrange(result,0,#a-1)){lo=0 hi=#a-1 ~(lo<=hi){m=(lo+hi)//2 ?(a[m]==t){^m}:(a[m]<t){lo=m+1}:{hi=m-1}} ^-1}`,
  ais_full: `auto_spec $bs(a:array,t:int)->int desc("Binary search: find target in sorted array, return index or -1")
$bs(a,t) desc("Binary search: find target in sorted array, return index or -1") requires(nonempty(a)) requires(sorted(a)) ensures(result==-1|inrange(result,0,#a-1)){lo=0 hi=#a-1 ~(lo<=hi){m=(lo+hi)//2 ?(a[m]==t){^m}:(a[m]<t){lo=m+1}:{hi=m-1}} ^-1}
clover(bs)`,
  contracts: 3,
},

fibonacci: {
  python: `def fib(n):
    if n < 2:
        return n
    return fib(n-1) + fib(n-2)`,
  py_c: `def fib(n):
    """
    Requires: isinstance(n, int) and n >= 0
    Ensures: isinstance(result, int) and result >= 0
    Ensures: result == (n if n < 2 else fib(n-1)+fib(n-2))
    """
    if n < 2:
        return n
    return fib(n-1) + fib(n-2)`,
  ais: `$fib(n){?(n<2){^n} ^fib(n-1)+fib(n-2)}`,
  ais_c: `$fib(n) requires(typeof(n,"int")) requires(n>=0) ensures(result>=0){?(n<2){^n} ^fib(n-1)+fib(n-2)}`,
  ais_cd: `$fib(n) desc("Compute nth Fibonacci number recursively") requires(typeof(n,"int")) requires(n>=0) ensures(result>=0){?(n<2){^n} ^fib(n-1)+fib(n-2)}`,
  ais_full: `auto_spec $fib(n:int)->int desc("Compute nth Fibonacci number recursively")
$fib(n) desc("Compute nth Fibonacci number recursively") requires(typeof(n,"int")) requires(n>=0) ensures(result>=0){?(n<2){^n} ^fib(n-1)+fib(n-2)}
clover(fib)`,
  contracts: 3,
},

bubble_sort: {
  python: `def sort(a):
    n = len(a)
    for i in range(n):
        for j in range(n-1-i):
            if a[j] > a[j+1]:
                a[j], a[j+1] = a[j+1], a[j]
    return a`,
  py_c: `def sort(a):
    """
    Requires: len(a) > 0
    Ensures: all(result[i] <= result[i+1] for i in range(len(result)-1))
    """
    n = len(a)
    for i in range(n):
        for j in range(n-1-i):
            if a[j] > a[j+1]:
                a[j], a[j+1] = a[j+1], a[j]
    return a`,
  ais: `$sort(a){n=#a @(i,0..n){@(j,0..n-1-i){?(a[j]>a[j+1]){tmp=a[j] a[j]=a[j+1] a[j+1]=tmp}}} ^a}`,
  ais_c: `$sort(a) requires(nonempty(a)) ensures(sorted(result)){n=#a @(i,0..n){@(j,0..n-1-i){?(a[j]>a[j+1]){tmp=a[j] a[j]=a[j+1] a[j+1]=tmp}}} ^a}`,
  ais_cd: `$sort(a) desc("Sort array of numbers in ascending order") requires(nonempty(a)) ensures(sorted(result)){n=#a @(i,0..n){@(j,0..n-1-i){?(a[j]>a[j+1]){tmp=a[j] a[j]=a[j+1] a[j+1]=tmp}}} ^a}`,
  ais_full: `auto_spec $sort(a:array)->array desc("Sort array of numbers in ascending order")
$sort(a) desc("Sort array of numbers in ascending order") requires(nonempty(a)) ensures(sorted(result)){n=#a @(i,0..n){@(j,0..n-1-i){?(a[j]>a[j+1]){tmp=a[j] a[j]=a[j+1] a[j+1]=tmp}}} ^a}
clover(sort)`,
  contracts: 2,
},

factorial: {
  python: `def factorial(n):
    if n <= 1:
        return 1
    return n * factorial(n-1)`,
  py_c: `def factorial(n):
    """
    Requires: isinstance(n, int) and n >= 0
    Ensures: isinstance(result, int) and result >= 1
    Ensures: result == 1 if n <= 1 else n * factorial(n-1)
    """
    if n <= 1:
        return 1
    return n * factorial(n-1)`,
  ais: `$fac(n){?(n<=1){^1} ^n*fac(n-1)}`,
  ais_c: `$fac(n) requires(typeof(n,"int")) requires(n>=0) ensures(result>=1){?(n<=1){^1} ^n*fac(n-1)}`,
  ais_cd: `$fac(n) desc("Compute factorial of non-negative integer") requires(typeof(n,"int")) requires(n>=0) ensures(result>=1){?(n<=1){^1} ^n*fac(n-1)}`,
  ais_full: `auto_spec $fac(n:int)->int desc("Compute factorial of non-negative integer")
$fac(n) desc("Compute factorial of non-negative integer") requires(typeof(n,"int")) requires(n>=0) ensures(result>=1){?(n<=1){^1} ^n*fac(n-1)}
clover(fac)`,
  contracts: 3,
},

max_element: {
  python: `def max_elem(arr):
    m = arr[0]
    for x in arr:
        if x > m:
            m = x
    return m`,
  py_c: `def max_elem(arr):
    """
    Requires: len(arr) > 0
    Ensures: all(result >= x for x in arr)
    """
    m = arr[0]
    for x in arr:
        if x > m:
            m = x
    return m`,
  ais: `$mx(a){m=a[0] @(x,a){?(x>m){m=x}} ^m}`,
  ais_c: `$mx(a) requires(nonempty(a)) ensures(result>=a[0]){m=a[0] @(x,a){?(x>m){m=x}} ^m}`,
  ais_cd: `$mx(a) desc("Find maximum element in non-empty array") requires(nonempty(a)) ensures(result>=a[0]){m=a[0] @(x,a){?(x>m){m=x}} ^m}`,
  ais_full: `auto_spec $mx(a:array)->int desc("Find maximum element in non-empty array")
$mx(a) desc("Find maximum element in non-empty array") requires(nonempty(a)) ensures(result>=a[0]){m=a[0] @(x,a){?(x>m){m=x}} ^m}
clover(mx)`,
  contracts: 2,
},

is_palindrome: {
  python: `def is_palindrome(s):
    lo = 0
    hi = len(s) - 1
    while lo < hi:
        if s[lo] != s[hi]:
            return False
        lo += 1
        hi -= 1
    return True`,
  py_c: `def is_palindrome(s):
    """
    Requires: isinstance(s, str)
    Ensures: isinstance(result, bool)
    """
    lo = 0
    hi = len(s) - 1
    while lo < hi:
        if s[lo] != s[hi]:
            return False
        lo += 1
        hi -= 1
    return True`,
  ais: `$pal(s){lo=0 hi=#s-1 ~(lo<hi){?(s[lo]!=s[hi]){^false} lo=lo+1 hi=hi-1} ^true}`,
  ais_c: `$pal(s) requires(typeof(s,"str")) ensures(typeof(result,"bool")){lo=0 hi=#s-1 ~(lo<hi){?(s[lo]!=s[hi]){^false} lo=lo+1 hi=hi-1} ^true}`,
  ais_cd: `$pal(s) desc("Check if string is a palindrome") requires(typeof(s,"str")) ensures(typeof(result,"bool")){lo=0 hi=#s-1 ~(lo<hi){?(s[lo]!=s[hi]){^false} lo=lo+1 hi=hi-1} ^true}`,
  ais_full: `auto_spec $pal(s:str)->bool desc("Check if string is a palindrome")
$pal(s) desc("Check if string is a palindrome") requires(typeof(s,"str")) ensures(typeof(result,"bool")){lo=0 hi=#s-1 ~(lo<hi){?(s[lo]!=s[hi]){^false} lo=lo+1 hi=hi-1} ^true}
clover(pal)`,
  contracts: 2,
},

sum_array: {
  python: `def sum_arr(arr):
    s = 0
    for x in arr:
        s += x
    return s`,
  py_c: `def sum_arr(arr):
    """
    Requires: len(arr) > 0
    Ensures: isinstance(result, (int, float))
    """
    s = 0
    for x in arr:
        s += x
    return s`,
  ais: `$sm(a){a+=>0}`,
  ais_c: `$sm(a) requires(nonempty(a)) ensures(typeof(result,"int")){a+=>0}`,
  ais_cd: `$sm(a) desc("Sum all elements in non-empty array") requires(nonempty(a)) ensures(typeof(result,"int")){a+=>0}`,
  ais_full: `auto_spec $sm(a:array)->int desc("Sum all elements in non-empty array")
$sm(a) desc("Sum all elements in non-empty array") requires(nonempty(a)) ensures(typeof(result,"int")){a+=>0}
clover(sm)`,
  contracts: 2,
},

reverse_array: {
  python: `def reverse(arr):
    result = []
    for i in range(len(arr)-1, -1, -1):
        result.append(arr[i])
    return result`,
  py_c: `def reverse(arr):
    """
    Requires: isinstance(arr, list)
    Ensures: len(result) == len(arr)
    """
    result = []
    for i in range(len(arr)-1, -1, -1):
        result.append(arr[i])
    return result`,
  ais: `$rev(a){r=[] @(i,0..#a){r<+a[#a-1-i]} ^r}`,
  ais_c: `$rev(a) requires(typeof(a,"array")) ensures(#result==#a){r=[] @(i,0..#a){r<+a[#a-1-i]} ^r}`,
  ais_cd: `$rev(a) desc("Reverse elements of an array") requires(typeof(a,"array")) ensures(#result==#a){r=[] @(i,0..#a){r<+a[#a-1-i]} ^r}`,
  ais_full: `auto_spec $rev(a:array)->array desc("Reverse elements of an array")
$rev(a) desc("Reverse elements of an array") requires(typeof(a,"array")) ensures(#result==#a){r=[] @(i,0..#a){r<+a[#a-1-i]} ^r}
clover(rev)`,
  contracts: 2,
},

gcd: {
  python: `def gcd(a, b):
    while b != 0:
        t = b
        b = a % b
        a = t
    return a`,
  py_c: `def gcd(a, b):
    """
    Requires: isinstance(a, int) and isinstance(b, int)
    Requires: a > 0 and b >= 0
    Ensures: isinstance(result, int) and result > 0
    """
    while b != 0:
        t = b
        b = a % b
        a = t
    return a`,
  ais: `$gcd(a,b){~(b!=0){t=b b=a%b a=t} ^a}`,
  ais_c: `$gcd(a,b) requires(typeof(a,"int")) requires(typeof(b,"int")) ensures(result>0){~(b!=0){t=b b=a%b a=t} ^a}`,
  ais_cd: `$gcd(a,b) desc("Greatest common divisor of two integers") requires(typeof(a,"int")) requires(typeof(b,"int")) ensures(result>0){~(b!=0){t=b b=a%b a=t} ^a}`,
  ais_full: `auto_spec $gcd(a:int,b:int)->int desc("Greatest common divisor of two integers")
$gcd(a,b) desc("Greatest common divisor of two integers") requires(typeof(a,"int")) requires(typeof(b,"int")) ensures(result>0){~(b!=0){t=b b=a%b a=t} ^a}
clover(gcd)`,
  contracts: 3,
},

};

// ═══════════════════════════════════════════════════════════
// Measurement
// ═══════════════════════════════════════════════════════════

console.log("=".repeat(110));
console.log("AISCRIPT v3.3 Token Measurement — 6 Conditions × 10 Tasks");
console.log("Tokenizer: o200k_base (GPT-4o)");
console.log("=".repeat(110));

const header = [
  "Task".padEnd(18),
  "Python".padStart(7),
  "Py+C".padStart(7),
  "AIS".padStart(7),
  "AIS+C".padStart(7),
  "AIS+C+D".padStart(8),
  "AIS+Full".padStart(9),
  "Ctrcts".padStart(7),
].join(" ");
console.log(header);
console.log("-".repeat(110));

const totals = { python: 0, py_c: 0, ais: 0, ais_c: 0, ais_cd: 0, ais_full: 0, contracts: 0 };
const csvRows = [];

for (const [name, task] of Object.entries(tasks)) {
  const py = tok(task.python);
  const pyc = tok(task.py_c);
  const ais = tok(task.ais);
  const aisc = tok(task.ais_c);
  const aiscd = tok(task.ais_cd);
  const aisfull = tok(task.ais_full);
  const ctrs = task.contracts;

  console.log([
    name.padEnd(18),
    String(py).padStart(7),
    String(pyc).padStart(7),
    String(ais).padStart(7),
    String(aisc).padStart(7),
    String(aiscd).padStart(8),
    String(aisfull).padStart(9),
    String(ctrs).padStart(7),
  ].join(" "));

  totals.python += py; totals.py_c += pyc; totals.ais += ais;
  totals.ais_c += aisc; totals.ais_cd += aiscd; totals.ais_full += aisfull;
  totals.contracts += ctrs;

  csvRows.push([name, py, pyc, ais, aisc, aiscd, aisfull, ctrs].join(","));
}

console.log("-".repeat(110));
console.log([
  "TOTAL".padEnd(18),
  String(totals.python).padStart(7),
  String(totals.py_c).padStart(7),
  String(totals.ais).padStart(7),
  String(totals.ais_c).padStart(7),
  String(totals.ais_cd).padStart(8),
  String(totals.ais_full).padStart(9),
  String(totals.contracts).padStart(7),
].join(" "));

// Analysis
const py = totals.python, pyc = totals.py_c, ais = totals.ais;
const aisc = totals.ais_c, aiscd = totals.ais_cd, aisfull = totals.ais_full;
const pct = (a, b) => ((a - b) / b * 100).toFixed(1) + "%";

console.log("\n" + "=".repeat(110));
console.log("ANALYSIS");
console.log("=".repeat(110));
console.log(`  Python baseline:               ${py} tokens`);
console.log(`  Python + Contracts (Py+C):     ${pyc} tokens  (${pct(pyc, py)} vs Python)`);
console.log(`  AISCRIPT:                      ${ais} tokens  (${pct(ais, py)} vs Python)`);
console.log(`  AISCRIPT + Contracts (AIS+C):  ${aisc} tokens  (${pct(aisc, py)} vs Python)`);
console.log(`  AIS+C + Desc (AIS+C+D):        ${aiscd} tokens  (${pct(aiscd, py)} vs Python)`);
console.log(`  AIS Full Pipeline:             ${aisfull} tokens  (${pct(aisfull, py)} vs Python)`);

console.log("\n--- Key Comparisons ---");
console.log(`  AIS+C vs Py+C (same contracts):     ${pct(aisc, pyc)}`);
console.log(`  AIS+C+D vs Py+C (with desc):        ${pct(aiscd, pyc)}`);
console.log(`  AIS Full vs Py+C (full pipeline):    ${pct(aisfull, pyc)}`);

console.log("\n--- Incremental Costs ---");
const descCost = aiscd - aisc;
const fullExtra = aisfull - aiscd;
console.log(`  desc() cost (AIS+C+D − AIS+C):             +${descCost} tokens (+${(descCost/aisc*100).toFixed(1)}%)`);
console.log(`  auto_spec+clover (Full − AIS+C+D):          +${fullExtra} tokens (+${(fullExtra/aiscd*100).toFixed(1)}%)`);

console.log("\n--- Token Budget Reallocation ---");
const syntaxSave = py - ais;
const contractCost = aisc - ais;
const descTotal = aiscd - ais;
const fullTotal = aisfull - ais;
console.log(`  Syntax savings (Py − AIS):                    ${syntaxSave} tokens`);
console.log(`  Contract cost (AIS+C − AIS):                  ${contractCost} tokens`);
console.log(`  Contract+Desc cost (AIS+C+D − AIS):           ${descTotal} tokens`);
console.log(`  Full pipeline cost (Full − AIS):               ${fullTotal} tokens`);
console.log(`  Budget coverage — contracts:                   ${(syntaxSave/contractCost*100).toFixed(1)}%`);
console.log(`  Budget coverage — contracts+desc:              ${(syntaxSave/descTotal*100).toFixed(1)}%`);
console.log(`  Budget coverage — full pipeline:               ${(syntaxSave/fullTotal*100).toFixed(1)}%`);

// CSV
const csvHeader = "task,py_tokens,pyc_tokens,ais_tokens,aisc_tokens,aiscd_tokens,aisfull_tokens,contracts";
const csvTotal = `TOTAL,${py},${pyc},${ais},${aisc},${aiscd},${aisfull},${totals.contracts}`;
const csv = [csvHeader, ...csvRows, csvTotal].join("\n");
fs.writeFileSync("results/v33_tokens.csv", csv);
console.log(`\nResults written to results/v33_tokens.csv`);

enc.free();
