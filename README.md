[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.19066819.svg)](https://doi.org/10.5281/zenodo.19066819)
# AISCRIPT v3.3

A programming language designed for LLM code generation. Trades syntactic verbosity for semantic contracts and intent verification.

**Key results** (GPT-4o token counts, 10 tasks):

| Condition | Tokens | vs Python |
|-----------|-------:|----------:|
| Python | 436 | — |
| Python + Contracts | 827 | +89.7% |
| AISCRIPT | 325 | **−25.5%** |
| AISCRIPT + Contracts | 476 | +9.2% |
| AISCRIPT + Contracts + Desc | 586 | +34.4% |
| AISCRIPT + Contracts + Desc vs Py+C | — | **−29.1%** |

## Quick start

```bash
# Run all 141 tests
python tests/test_interpreter.py    # 27 core tests
python tests/test_v31_features.py   # 31 type hint / pipe / declare tests
python tests/test_v32_features.py   # 54 semantic shorthand tests
python tests/test_v33_features.py   # 29 Self-Spec + Clover tests

# Run demos
python demos/demo_v33.py            # Self-Spec + Clover demo

# Measure tokens (requires: npm install tiktoken)
node benchmarks/measure_v33_exact.js
```

## Language overview

```
; Symbols: $ = fn, ? = if, ~ = while, @ = for, ^ = return, ! = print, # = len
$factorial(n:int)->int
  desc("Compute factorial of non-negative integer")
  requires(n >= 0)
  ensures(result >= 1)
{
  ?(n <= 1){ ^1 }
  ^n * factorial(n - 1)
}

; Self-Spec: generate contracts from natural language
auto_spec $sort(arr:array)->array desc("Sort array ascending")
; → declare $sort(arr)->array requires(nonempty(arr)) ensures(sorted(result))

; Clover: triangular consistency check (code ↔ contracts ↔ desc)
clover(factorial)
; → PASS (6/6 checks)
```

## Project structure

```
src/              Language implementation (Python, ~2700 lines)
  lexer.py        Tokenizer
  parser.py       Recursive descent parser
  ast.py          AST node definitions + pretty printer
  eval.py         Tree-walking evaluator + contracts + Self-Spec + Clover
  transpiler.py   Python → AISCRIPT automatic transpiler

tests/            141 tests across 4 suites
demos/            Interactive feature demos (v3.1, v3.2, v3.3)
benchmarks/       Token measurement scripts (tiktoken o200k_base)
results/          CSV data for all experiments
PAPER_FINAL.md    Full paper with §14 addendum (v3.3)
```

## Version history

| Version | Feature | Token reduction |
|---------|---------|:--------------:|
| v3.0 | Symbol syntax, requires/ensures | −20.7% |
| v3.1 | Type hints, declare, pipe | −24.7% |
| v3.2 | Semantic shorthands (swap, push, accumulate, guard) | −52.4% chars |
| v3.3 | **Self-Spec (auto_spec) + Clover (desc, clover)** | −25.5% (6-cond) |

## Paper

See [PAPER_FINAL.md](PAPER_FINAL.md) — "Token Budget Reallocation: Trading Syntactic Verbosity for Semantic Contracts in LLM Code Generation"

## License

[MIT](LICENSE)
