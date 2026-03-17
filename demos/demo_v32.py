"""AISCRIPT v3.2 — Semantic Shorthand Layer Demo

Demonstrates all v3.2 features inspired by Token Sugar (arXiv:2512.08266).
Where Token Sugar is a pre/post-processor for existing languages,
AISCRIPT builds semantic shorthands directly into the grammar.
"""
import sys
sys.path.insert(0, '.')
from src import run

def demo(title, code):
    print(f"\n{'─'*50}")
    print(f"  {title}")
    print(f"{'─'*50}")
    print(f"  Code: {code.strip()}")
    print(f"  Output:", end=" ")
    ev = run(code, quiet=True)
    for line in ev.output:
        print(line, end=" ")
    print()

print("=" * 55)
print("  AISCRIPT v3.2 — Semantic Shorthand Demo")
print("=" * 55)

# ── Swap ──
demo("Swap (<=>)",
     'a=1\nb=2\na<=>b\n!(`a={a} b={b}`)')

# ── Push ──
demo("Array Push (<+)",
     'arr=[]\narr<+10\narr<+20\narr<+30\n!(arr)')

# ── Accumulate ──
demo("Accumulate (+=>)",
     '!([1,2,3,4,5]+=>0)')

# ── Guard ──
demo("Guard Clause",
     '$safe_div(a,b) guard(b!=0,0){ ^a/b }\n!(safe_div(10,3))\n!(safe_div(10,0))')

# ── Conditional Assign ──
demo("Conditional Assign (?=)",
     'name?="","anonymous"\n!(`hello {name}`)')

# ── String Interpolation ──
demo("String Interpolation (`...`)",
     'x=42\n!(`the answer is {x} and double is {x*2}`)')

# ── Builtins ──
demo("min/max/abs Builtins",
     '!(min(3,7))\n!(max(3,7))\n!(abs(-5))')

# ── Combined: Real-world function ──
demo("Combined — Statistics Function",
     """$stats(data:array)->str
  guard(#data>0,"empty")
{
  ^`n={#data} sum={data+=>0} min={min(data)} max={max(data)}`
}
!(stats([3,1,4,1,5,9,2,6]))
!(stats([]))""")

# ── Combined: Data pipeline ──
demo("Combined — Data Pipeline",
     """$pipeline(raw){
  result=[]
  @(x,raw){?(x>0){result<+x*2}}
  ^`processed {#result} items, total={result+=>0}`
}
!(pipeline([3,-1,4,-2,5]))""")

print(f"\n{'='*55}")
print(f"  All v3.2 semantic shorthands demonstrated.")
print(f"  Token Sugar insight: built into grammar, not pre/post.")
print(f"{'='*55}")
