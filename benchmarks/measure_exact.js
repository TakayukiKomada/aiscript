/**
 * Token Budget Reallocation — Exact GPT-4o Token Measurement
 * Uses tiktoken (WASM) for o200k_base encoding (GPT-4o/4o-mini)
 */

const { encoding_for_model } = require('tiktoken');
const enc = encoding_for_model('gpt-4o');

// ═══════════════════════════════════════════════════════
// All 10 benchmark tasks × 4 conditions
// ═══════════════════════════════════════════════════════

const TASKS = {
  fizzbuzz: {
    python: `
def fizzbuzz(n):
    if n % 15 == 0:
        return "FizzBuzz"
    elif n % 3 == 0:
        return "Fizz"
    elif n % 5 == 0:
        return "Buzz"
    else:
        return str(n)
`,
    aiscript: `$fb(n){
?(n%15==0){^"FizzBuzz"}:(n%3==0){^"Fizz"}:(n%5==0){^"Buzz"}:{^n}
}`,
    python_contract: `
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
`,
    aiscript_contract: `$fb(n) requires(typeof(n,"int")) requires(n>0) ensures(typeof(result,"str")){
?(n%15==0){^"FizzBuzz"}:(n%3==0){^"Fizz"}:(n%5==0){^"Buzz"}:{^n}
}`,
    contracts: 3
  },

  binary_search: {
    python: `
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
`,
    aiscript: `$bsearch(arr,t){
lo=0
hi=#arr-1
~(lo<=hi){
m=(lo+hi)/2
?(arr[m]==t){^m}:(arr[m]<t){lo=m+1}:{hi=m-1}
}
^-1
}`,
    python_contract: `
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
`,
    aiscript_contract: `$bsearch(arr,t) requires(nonempty(arr)) requires(sorted(arr)) ensures(result==-1|inrange(result,0,#arr-1)){
lo=0
hi=#arr-1
~(lo<=hi){
m=(lo+hi)/2
?(arr[m]==t){^m}:(arr[m]<t){lo=m+1}:{hi=m-1}
}
^-1
}`,
    contracts: 3
  },

  fibonacci: {
    python: `
def fibonacci(n):
    if n < 2:
        return n
    return fibonacci(n - 1) + fibonacci(n - 2)
`,
    aiscript: `$fib(n){
?(n<2){^n}:{^fib(n-1)+fib(n-2)}
}`,
    python_contract: `
def fibonacci(n):
    """
    Requires: isinstance(n, int)
    Requires: n >= 0
    Ensures: isinstance(result, int) and result >= 0
    """
    if n < 2:
        return n
    return fibonacci(n - 1) + fibonacci(n - 2)
`,
    aiscript_contract: `$fib(n) requires(typeof(n,"int")) requires(n>=0) ensures(result>=0){
?(n<2){^n}:{^fib(n-1)+fib(n-2)}
}`,
    contracts: 3
  },

  bubble_sort: {
    python: `
def bubble_sort(arr):
    n = len(arr)
    for i in range(n):
        for j in range(0, n - i - 1):
            if arr[j] > arr[j + 1]:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
    return arr
`,
    aiscript: `$bsort(a){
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
}`,
    python_contract: `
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
`,
    aiscript_contract: `$bsort(a) requires(nonempty(a)) ensures(sorted(result)){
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
}`,
    contracts: 2
  },

  factorial: {
    python: `
def factorial(n):
    if n <= 1:
        return 1
    return n * factorial(n - 1)
`,
    aiscript: `$fact(n){
?(n<=1){^1}:{^n*fact(n-1)}
}`,
    python_contract: `
def factorial(n):
    """
    Requires: isinstance(n, int)
    Requires: n >= 0
    Ensures: isinstance(result, int) and result >= 1
    """
    if n <= 1:
        return 1
    return n * factorial(n - 1)
`,
    aiscript_contract: `$fact(n) requires(typeof(n,"int")) requires(n>=0) ensures(result>=1){
?(n<=1){^1}:{^n*fact(n-1)}
}`,
    contracts: 3
  },

  max_element: {
    python: `
def max_element(arr):
    if len(arr) == 0:
        return None
    m = arr[0]
    for i in range(1, len(arr)):
        if arr[i] > m:
            m = arr[i]
    return m
`,
    aiscript: `$mx(a){
?(#a==0){^_}
m=a[0]
@(i,1..#a){
?(a[i]>m){m=a[i]}
}
^m
}`,
    python_contract: `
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
`,
    aiscript_contract: `$mx(a) requires(nonempty(a)) ensures(result>=a[0]){
m=a[0]
@(i,1..#a){
?(a[i]>m){m=a[i]}
}
^m
}`,
    contracts: 2
  },

  is_palindrome: {
    python: `
def is_palindrome(s):
    n = len(s)
    for i in range(n // 2):
        if s[i] != s[n - 1 - i]:
            return False
    return True
`,
    aiscript: `$ispal(s){
n=#s
@(i,0..n/2){
?(s[i]!=s[n-1-i]){^false}
}
^true
}`,
    python_contract: `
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
`,
    aiscript_contract: `$ispal(s) requires(typeof(s,"str")) ensures(typeof(result,"bool")){
n=#s
@(i,0..n/2){
?(s[i]!=s[n-1-i]){^false}
}
^true
}`,
    contracts: 2
  },

  sum_array: {
    python: `
def sum_array(arr):
    total = 0
    for x in arr:
        total = total + x
    return total
`,
    aiscript: `$sum(a){
t=0
@(x,a){t=t+x}
^t
}`,
    python_contract: `
def sum_array(arr):
    """
    Requires: isinstance(arr, list) and all(isinstance(x, (int, float)) for x in arr)
    Ensures: isinstance(result, (int, float))
    """
    total = 0
    for x in arr:
        total = total + x
    return total
`,
    aiscript_contract: `$sum(a) requires(nonempty(a)) ensures(typeof(result,"int")){
t=0
@(x,a){t=t+x}
^t
}`,
    contracts: 2
  },

  reverse_array: {
    python: `
def reverse_array(arr):
    result = []
    for i in range(len(arr) - 1, -1, -1):
        result.append(arr[i])
    return result
`,
    aiscript: `$rev(a){
r=[]
@(i,0..#a){
r=r++[a[#a-1-i]]
}
^r
}`,
    python_contract: `
def reverse_array(arr):
    """
    Requires: isinstance(arr, list)
    Ensures: len(result) == len(arr)
    """
    result = []
    for i in range(len(arr) - 1, -1, -1):
        result.append(arr[i])
    return result
`,
    aiscript_contract: `$rev(a) requires(nonempty(a)) ensures(#result==#a){
r=[]
@(i,0..#a){
r=r++[a[#a-1-i]]
}
^r
}`,
    contracts: 2
  },

  gcd: {
    python: `
def gcd(a, b):
    while b != 0:
        temp = b
        b = a % b
        a = temp
    return a
`,
    aiscript: `$gcd(a,b){
~(b!=0){
t=b
b=a%b
a=t
}
^a
}`,
    python_contract: `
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
`,
    aiscript_contract: `$gcd(a,b) requires(typeof(a,"int")) requires(a>0) ensures(result>0){
~(b!=0){
t=b
b=a%b
a=t
}
^a
}`,
    contracts: 3
  }
};

// ═══════════════════════════════════════════════════════
// Measure
// ═══════════════════════════════════════════════════════

function countTokens(code) {
  return enc.encode(code.trim()).length;
}

const variants = ['python', 'aiscript', 'python_contract', 'aiscript_contract'];
const shortName = { python: 'Py', aiscript: 'AIS', python_contract: 'Py+C', aiscript_contract: 'AIS+C' };

console.log('='.repeat(100));
console.log('TOKEN BUDGET REALLOCATION — EXACT GPT-4o TOKEN COUNTS (o200k_base)');
console.log('='.repeat(100));
console.log();

const header = 'Task                   Py   AIS  Py+C AIS+C  AIS/Py  AIS+C/Py AIS+C/Py+C  Contracts';
console.log(header);
console.log('-'.repeat(header.length));

const totals = { python: 0, aiscript: 0, python_contract: 0, aiscript_contract: 0 };
const rows = [];

for (const [name, task] of Object.entries(TASKS)) {
  const row = { task: name };
  for (const v of variants) {
    const t = countTokens(task[v]);
    row[v] = t;
    totals[v] += t;
  }
  
  const r1 = (row.aiscript / row.python * 100).toFixed(1);
  const r2 = (row.aiscript_contract / row.python * 100).toFixed(1);
  const r3 = (row.aiscript_contract / row.python_contract * 100).toFixed(1);
  
  console.log(
    `${name.padEnd(18)} ${String(row.python).padStart(5)} ${String(row.aiscript).padStart(5)} ` +
    `${String(row.python_contract).padStart(5)} ${String(row.aiscript_contract).padStart(5)}  ` +
    `${r1.padStart(6)}% ${r2.padStart(8)}% ${r3.padStart(10)}%  ${String(task.contracts).padStart(9)}`
  );
  rows.push(row);
}

console.log('-'.repeat(header.length));
const r1 = (totals.aiscript / totals.python * 100).toFixed(1);
const r2 = (totals.aiscript_contract / totals.python * 100).toFixed(1);
const r3 = (totals.aiscript_contract / totals.python_contract * 100).toFixed(1);
console.log(
  `${'TOTAL'.padEnd(18)} ${String(totals.python).padStart(5)} ${String(totals.aiscript).padStart(5)} ` +
  `${String(totals.python_contract).padStart(5)} ${String(totals.aiscript_contract).padStart(5)}  ` +
  `${r1.padStart(6)}% ${r2.padStart(8)}% ${r3.padStart(10)}%`
);

const py = totals.python;
const ais = totals.aiscript;
const pyc = totals.python_contract;
const aisc = totals.aiscript_contract;
const syntaxSave = py - ais;
const contractCost = aisc - ais;
const netSave = py - aisc;

console.log();
console.log('='.repeat(70));
console.log('KEY FINDINGS (EXACT GPT-4o TOKENS)');
console.log('='.repeat(70));
console.log(`
1. SYNTAX EFFICIENCY (Python → AISCRIPT, no contracts):
   ${py} → ${ais} tokens (${((1-ais/py)*100).toFixed(1)}% reduction)

2. CONTRACT OVERHEAD (AISCRIPT → AISCRIPT+Contracts):
   ${ais} → ${aisc} tokens (+${contractCost} tokens for 25 contract clauses)

3. TOKEN BUDGET REALLOCATION (Python → AISCRIPT+Contracts):
   ${py} → ${aisc} tokens (${((1-aisc/py)*100).toFixed(1)}% ${aisc < py ? 'reduction ✓' : 'increase'})
   → AISCRIPT+Contracts vs plain Python: ${aisc < py ? 'SMALLER (hypothesis confirmed!)' : aisc === py ? 'EQUAL' : 'LARGER (+' + (aisc-py) + ' tokens)'}

4. VERSUS Python+Contracts (equivalent specification):
   ${pyc} → ${aisc} tokens (${((1-aisc/pyc)*100).toFixed(1)}% reduction)

5. THE REALLOCATION BUDGET:
   Tokens saved by syntax:    ${syntaxSave}
   Tokens spent on contracts: ${contractCost}
   Net vs Python:             ${netSave > 0 ? '+' : ''}${netSave}
   → Budget ${syntaxSave > contractCost ? 'SURPLUS: ' + (syntaxSave-contractCost) + ' tokens left over' : 'DEFICIT: contracts cost ' + (contractCost-syntaxSave) + ' more tokens than syntax saves'}
`);

// CSV
console.log('--- CSV ---');
console.log('task,py_tokens,ais_tokens,pyc_tokens,aisc_tokens,contracts');
for (const row of rows) {
  const name = row.task;
  console.log(`${name},${row.python},${row.aiscript},${row.python_contract},${row.aiscript_contract},${TASKS[name].contracts}`);
}
console.log(`TOTAL,${py},${ais},${pyc},${aisc},25`);

enc.free();
