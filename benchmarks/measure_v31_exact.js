/**
 * Exact token measurement for AISCRIPT v3.1 features
 * Uses tiktoken o200k_base (GPT-4o tokenizer)
 */
const tiktoken = require("tiktoken");
const enc = tiktoken.get_encoding("o200k_base");

function countTokens(code) {
  return enc.encode(code).length;
}

// ── Task pairs: Python (typed) vs AISCRIPT v3.1 ──
const tasks = {
  typed_add: {
    python: `def add(a: int, b: int) -> int:\n    return a + b`,
    aiscript: `$add(a:int,b:int)->int{^a+b}`,
  },
  
  typed_clamp: {
    python: `def clamp(x: int, lo: int, hi: int) -> int:
    """
    Requires: lo <= hi
    Ensures: lo <= result <= hi
    """
    if x < lo:
        return lo
    elif x > hi:
        return hi
    else:
        return x`,
    aiscript: `$clamp(x:int,lo:int,hi:int)->int requires(lo<=hi) ensures(inrange(result,lo,hi)){
?(x<lo){^lo}:(x>hi){^hi}:{^x}
}`,
  },
  
  declare_sort: {
    python: `# Specification (as comments/docstring — Python has no declare)
# sort(a: list) -> list
#   Requires: len(a) > 0
#   Ensures: result is sorted

def sort(a: list) -> list:
    """
    Requires: len(a) > 0
    Ensures: result is sorted
    """
    n = len(a)
    for i in range(n):
        for j in range(n - 1 - i):
            if a[j] > a[j+1]:
                a[j], a[j+1] = a[j+1], a[j]
    return a`,
    aiscript: `declare $sort(a:array)->array requires(nonempty(a)) ensures(sorted(result))
$sort(a:array)->array requires(nonempty(a)) ensures(sorted(result)){
n=#a
@(i,0..n){@(j,0..n-1-i){?(a[j]>a[j+1]){tmp=a[j] a[j]=a[j+1] a[j+1]=tmp}}}
^a
}`,
  },
  
  pipe_transform: {
    python: `def double(x: int) -> int:
    return x * 2

def inc(x: int) -> int:
    return x + 1

def square(x: int) -> int:
    return x * x

result = square(inc(double(3)))`,
    aiscript: `$double(x:int)->int{^x*2}
$inc(x:int)->int{^x+1}
$square(x:int)->int{^x*x}
result=3|>double|>inc|>square`,
  },
  
  typed_bsearch: {
    python: `def binary_search(arr: list, target: int) -> int:
    """
    Requires: len(arr) > 0
    Requires: arr is sorted
    Ensures: result == -1 or (0 <= result < len(arr))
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
    aiscript: `$bsearch(arr:array,target:int)->int
  requires(nonempty(arr))
  requires(sorted(arr))
  ensures(result==-1|inrange(result,0,#arr-1))
{
lo=0 hi=#arr-1
~(lo<=hi){m=(lo+hi)//2 ?(arr[m]==target){^m}:(arr[m]<target){lo=m+1}:{hi=m-1}}
^-1
}`,
  },
  
  pipe_array: {
    python: `def process(data: list) -> int:
    doubled = [x * 2 for x in data]
    filtered = [x for x in doubled if x > 5]
    total = 0
    for x in filtered:
        total += x
    return total`,
    aiscript: `$process(data:array)->int{
^data|>\\(d)->d>>(\\(x)->x*2)|>\\(d)->d<<(\\(x)->x>5)|>\\(d)->d<+>(\\(a,b)->a+b,0)
}`,
  },
};

// ── Measure ──
console.log("task,py_tokens,ais_tokens,py_chars,ais_chars,token_reduction,char_reduction");

let totalPy = 0, totalAis = 0;
let totalPyC = 0, totalAisC = 0;

for (const [name, pair] of Object.entries(tasks)) {
  const pyTok = countTokens(pair.python);
  const aisTok = countTokens(pair.aiscript);
  const pyChar = pair.python.length;
  const aisChar = pair.aiscript.length;
  
  totalPy += pyTok;
  totalAis += aisTok;
  totalPyC += pyChar;
  totalAisC += aisChar;
  
  const tokRed = ((1 - aisTok / pyTok) * 100).toFixed(1);
  const charRed = ((1 - aisChar / pyChar) * 100).toFixed(1);
  
  console.log(`${name},${pyTok},${aisTok},${pyChar},${aisChar},${tokRed}%,${charRed}%`);
}

const totalTokRed = ((1 - totalAis / totalPy) * 100).toFixed(1);
const totalCharRed = ((1 - totalAisC / totalPyC) * 100).toFixed(1);
console.log(`TOTAL,${totalPy},${totalAis},${totalPyC},${totalAisC},${totalTokRed}%,${totalCharRed}%`);

console.log(`\n=== v3.1 Token Efficiency (GPT-4o exact) ===`);
console.log(`Python (typed+contracts): ${totalPy} tokens`);
console.log(`AISCRIPT v3.1:            ${totalAis} tokens`);
console.log(`Token reduction:          ${totalTokRed}%`);
console.log(`Character reduction:      ${totalCharRed}%`);
console.log(`Tokenizer tax:            ${(parseFloat(totalCharRed) - parseFloat(totalTokRed)).toFixed(1)}pp lost to BPE co-adaptation`);

enc.free();
