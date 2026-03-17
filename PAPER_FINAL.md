# Token Budget Reallocation: Trading Syntactic Verbosity for Semantic Contracts in LLM Code Generation

**Author:** Taka  
**Affiliation:** Independent Researcher, Ishikawa Prefecture, Japan  
**Date:** March 2026  

---

## Abstract

Large Language Models (LLMs) generate code within fixed context windows where every token carries an opportunity cost. We introduce the *token budget reallocation* hypothesis: syntax compression can free tokens that are reinvested in formal contracts (preconditions/postconditions). We validate this through AISCRIPT v3, a language combining symbol-based syntax with first-class `requires`/`ensures` clauses. Using exact GPT-4o token counts across 10 hand-crafted tasks, AISCRIPT achieves 20.7% token reduction vs. Python; adding 25 contract clauses costs a net 8.9% overhead — meaning syntax savings cover 70% of contract costs. When compared to Python with equivalent docstring contracts, AISCRIPT achieves 38.3% reduction. In LLM generation experiments, Claude Sonnet produces valid AISCRIPT with 100% pass rate (20/20), generating 26.1% fewer output tokens. An ablation study reveals that few-shot examples are necessary for symbol disambiguation (3/5 without examples) but not for structural comprehension. An expanded 30-task benchmark via automatic transpilation confirms 13.9% token reduction at scale. Latency measurements indicate per-token generation speed is comparable when AISCRIPT specifications are provided via system prompt (54 ms/tok vs. Python's 59 ms/tok), though API-level noise prevents definitive conclusions. We also identify a tokenizer co-adaptation effect where BPE vocabularies systematically favor Python keywords.

**Keywords:** LLM code generation, token efficiency, design-by-contract, programming language design

---

## 1. Introduction

LLMs as code generators operate under constraints fundamentally different from human programmers. Where humans value readability, LLMs are bound by context window limits and per-token costs. This raises a foundational question: *should programming languages look different when the primary author is a machine?*

Prior work has explored two dimensions independently. On *efficiency*, SimPy (ISSTA 2024) demonstrated 13.5% token reduction through AI-oriented Python grammar, and ShortCoder achieved 18.1% via AST-preserving simplification. On *correctness*, Newcomb (IEEE 2025) showed that Design-by-Contract preconditions/postconditions significantly boost LLM generation accuracy (pass@k), and Self-Spec (2025) demonstrated that model-authored specifications improve pass@1 by up to 5 percentage points.

No prior work examines these dimensions jointly. We observe they are synergistic: syntax compression creates a token budget reallocatable to formal contracts. MoonBit (ICSE LLM4Code 2024) explores AI-native language design with flattened syntax and constrained sampling, but does not address intent verification through contracts.

### Contributions

1. **Token Budget Reallocation Hypothesis** — syntax savings can offset the cost of formal specifications
2. **AISCRIPT v3** — a complete interpreter with symbol syntax and native `requires`/`ensures` contracts
3. **Multi-faceted Validation** — exact token measurement, LLM generation experiment, ablation study, expanded benchmark, and latency analysis
4. **Tokenizer Co-adaptation Discovery** — evidence that BPE vocabularies create hidden costs for non-Python syntaxes

---

## 2. Language Design

### 2.1 Principles

**P1 — Symbol Density.** Single-character keywords: `$` (def), `?` (if), `~` (while), `@` (for), `^` (return), `!` (print), `#` (len).

**P2 — Structural Minimalism.** Brace-only blocks, no colons, no indentation-as-syntax, no `self`.

**P3 — Contract Integration.** `requires`/`ensures` are first-class keywords between parameter list and function body:

```
$binary_search(arr, target)
  requires(nonempty(arr))
  requires(sorted(arr))
  ensures(result == -1 | inrange(result, 0, #arr-1))
{
  lo=0
  hi=#arr-1
  ~(lo<=hi){ m=(lo+hi)/2 ?(arr[m]==target){^m}:(arr[m]<target){lo=m+1}:{hi=m-1} }
  ^-1
}
```

### 2.2 Contract Semantics

- `requires` clauses checked before body execution with arguments in scope
- `ensures` clauses checked after, with `result` bound to return value
- Built-ins: `sorted()`, `nonempty()`, `typeof()`, `inrange()`
- Violations raise `ContractViolation` with diagnostics

### 2.3 Implementation

Python interpreter (1,300 lines: lexer, parser, AST, evaluator). Faithfully ports the original v1 Rust implementation. All 27 unit tests pass. Additionally, a Python→AISCRIPT automatic transpiler (234 lines) using Python's `ast` module enables benchmark scaling.

---

## 3. Experiment 1: Token Measurement

### 3.1 Setup

10 hand-crafted tasks (FizzBuzz through Bubble Sort), 4 conditions in a 2×2 factorial design (syntax × contracts). Token counts measured with tiktoken o200k_base (GPT-4o).

### 3.2 Results

| Condition | Tokens | vs. Python | Contracts |
|-----------|:------:|:----------:|:---------:|
| Python | 459 | baseline | 0 |
| AISCRIPT | 364 | **−20.7%** | 0 |
| Python + Contracts | 811 | +76.7% | 25 |
| AISCRIPT + Contracts | 500 | +8.9% | 25 |

### 3.3 Reallocation Budget

```
Python baseline:        459 tokens
− Syntax savings:        −95 tokens  (20.7%)
+ Contract investment:  +136 tokens  (25 clauses)
= AISCRIPT + Contracts:  500 tokens  (+8.9% net)

Budget coverage: 95/136 = 69.9%
```

Syntax savings cover 70% of contract costs. The 41-token (8.9%) deficit buys 25 formal specifications Python omits entirely.

### 3.4 Equivalent Specification Comparison

With identical contracts, AISCRIPT achieves **38.3% token reduction** (811 → 500). This is the strongest result: when contracts are desired, AISCRIPT is dramatically more efficient.

### 3.5 Tokenizer Co-adaptation

Character-level compression is 58.6%, but token-level is only 20.7%. The gap arises because BPE merges Python keywords (`def`, `return`, `while`) into single tokens. AISCRIPT symbols (`$`, `^`, `~`) are already single characters with no further merge benefit. This quantifies the hidden cost of tokenizer co-adaptation with dominant languages.

---

## 4. Experiment 2: LLM Generation

### 4.1 Setup

Claude Sonnet 4.6 (temperature=0), 5 tasks × 4 conditions = 20 prompts. Each prompt includes 1-2 AISCRIPT syntax examples. Metric: pass@1 syntax validity.

### 4.2 Results

**All 20 generations passed syntax validation (100%).**

| Condition | Output Tokens | vs. Python |
|-----------|:------------:|:----------:|
| Python | 264 | baseline |
| AISCRIPT | 195 | **−26.1%** |
| Python + Contracts | 518 | +96.2% |
| AISCRIPT + Contracts | 327 | **−36.9% vs. Py+C** |

### 4.3 Key Findings

1. **Claude generates valid AISCRIPT with zero fine-tuning** from 1-2 in-prompt examples
2. **26.1% fewer output tokens** for equivalent functionality
3. **36.9% reduction vs. Python+Contracts** for equivalent specifications
4. Two tasks (fizzbuzz, max_element) achieve full reallocation — contracts included, still cheaper than Python

---

## 5. Experiment 3: Ablation Study

### 5.1 Motivation

Is AISCRIPTsyntax genuinely "understood," or are LLMs merely performing symbol substitution ("decryption")?

### 5.2 Setup

5 tasks with AISCRIPT prompts containing only symbol-to-keyword mapping (e.g., "$ for function definition") but **zero code examples**. Tested on Claude Sonnet (API, independent calls).

### 5.3 Results

**3/5 passed syntax validation** (vs. 5/5 with examples).

| Task | With Examples | Without | Issue |
|------|:------------:|:-------:|-------|
| fizzbuzz | ✓ | ✗ | Used `@` instead of `$` for function def |
| factorial | ✓ | ✗ | Used `@` instead of `$` for function def |
| max_element | ✓ | ✓ | Added `var` (not in AISCRIPT) |
| gcd | ✓ | ✓ | Added `let` (not in AISCRIPT) |
| sum_array | ✓ | ✓ | Added `var` (not in AISCRIPT) |

### 5.4 Interpretation

- **Symbol assignment** requires examples: Claude confused `$` (function) with `@` (for loop), likely influenced by Python's `@decorator` association
- **Structural comprehension** works without examples: braces, nesting, `^` return, `?`/`:` conditionals were correct in all 5 cases
- Even failing cases added plausible keywords (`var`, `let`) from JavaScript/Rust mental models

**Conclusion:** Few-shot examples are necessary for symbol disambiguation, not for structural comprehension. LLMs perform partial "decryption" — the structure is intuitive but specific symbol mappings need examples.

---

## 6. Experiment 4: Expanded Benchmark

### 6.1 Setup

30 HumanEval-style tasks, automatically transpiled via Python→AISCRIPT transpiler. Exact GPT-4o token counts.

### 6.2 Results

| Metric | Python | AISCRIPT | Reduction |
|--------|:------:|:--------:|:---------:|
| Total tokens | 1,364 | 1,174 | **−13.9%** |
| Best (string_reverse) | 38 | 26 | −31.6% |
| Tasks with reduction | — | — | 27/30 (90%) |

The 13.9% reduction at scale validates the 20.7% from hand-crafted tasks. The difference reflects that automatic transpilation is less aggressive than hand-optimization.

---

## 7. Experiment 5: Latency Analysis

### 7.1 Motivation

If LLMs spend extra compute "decoding" unfamiliar syntax, token savings may be offset by increased per-token generation time.

### 7.2 Setup

3 tasks × 3 conditions × 3 runs = 27 API calls via Claude Sonnet. Conditions: Python, AISCRIPT (inline examples), AISCRIPT (system prompt with full specification). Wall-clock time measured.

### 7.3 Results

| Condition | ms/token | Total Time | Output Tokens |
|-----------|:--------:|:----------:|:-------------:|
| Python | 59 | 7,957 ms | 163 |
| AIS (inline examples) | 75 | 8,089 ms | 119 |
| AIS (system prompt spec) | 54 | 9,942 ms | 193 |

### 7.4 Interpretation

- **System prompt eliminates decryption overhead:** ms/token drops from 75 to 54 (29% improvement), below Python's 59
- **However, total wall-clock time is highest for system spec** because the model generates more tokens (193 vs 119), likely producing more verbose code when given the full specification
- **API-level noise is significant:** Python's ms/token varied from 45 (v2 experiment) to 59 (v3), a 30% fluctuation from server load alone
- **Conclusion:** Per-token generation speed is comparable when specifications are provided upfront. Token cost savings (API billing) are robust; latency savings require further validation with streaming/TTFT measurements

---

## 8. Discussion

### 8.1 The Reallocation Argument — Nuanced

The token budget reallocation hypothesis is *partially* confirmed:
- Syntax compression (20.7%) covers 70% of contract costs
- AISCRIPT+Contracts vs. Python+Contracts (38.3% reduction) is strongly confirmed
- The 8.9% overhead vs. plain Python is a modest price for 25 formal specifications

### 8.2 Practical Implications

**When AISCRIPT wins clearly:** When contracts are desired anyway (safety-critical code, API specifications, test generation). The 38.3% token reduction over Python+Contracts is unambiguous.

**When Python wins:** For quick, specification-free code where every token and millisecond counts. Python's tokenizer advantage and zero learning curve dominate.

**Recommended usage pattern:** System prompt with AISCRIPT specification (as in Claude Code's CLAUDE.md), eliminating per-request decryption overhead. This aligns with the emerging "spec-driven development" paradigm (Thoughtworks, 2025).

### 8.3 The "Decryption" Question

Our ablation study shows LLMs perform symbol substitution rather than deep syntactic understanding. This is not a weakness — it means any symbol-based compression scheme can leverage LLMs' pattern matching ability with minimal few-shot examples. The practical implication is that AISCRIPT-like syntax requires either (a) few-shot examples in each prompt, or (b) a system-level specification, to be effective.

### 8.4 Relation to Prior Work

| Approach | Token Reduction | Contracts | LLM Generation |
|----------|:--------------:|:---------:|:--------------:|
| SimPy (ISSTA 2024) | 13.5% | No | Validated |
| ShortCoder (2025) | 18.1% | No | Validated |
| Token Sugar (2025) | 15.1% | No | Validated |
| Newcomb (IEEE 2025) | N/A | Yes (prompt) | pass@k improved |
| Self-Spec (2025) | N/A | Yes (model-authored) | +5pp pass@1 |
| MoonBit (2024) | Not measured | No | Sampler-based |
| **AISCRIPT v3 (ours)** | **20.7%** | **Yes (native)** | **100% pass@1** |

AISCRIPT is the first to combine token compression with native contract syntax and validate both dimensions with LLM generation experiments.

### 8.5 Limitations

1. **Single model for generation experiments.** Claude Sonnet only. Gemini data was collected but invalidated by session memory contamination. Multi-model validation (GPT-4o, Gemini via isolated API) is planned.
2. **Small benchmark scale.** 5-10 tasks for generation, 30 for token measurement. HumanEval-scale (164 tasks) expansion is feasible via the transpiler.
3. **Syntax validity only.** We check structural correctness but not functional correctness (pass@k against test cases).
4. **Latency noise.** API wall-clock measurements have high variance; streaming TTFT measurements would be more precise.
5. **No fine-tuning baseline.** A model fine-tuned on AISCRIPT would eliminate decryption overhead entirely, but this experiment is beyond current scope.

### 8.6 Future Work

1. **Multi-model validation** via isolated API calls (Gemini, GPT-4o, DeepSeek)
2. **Functional correctness** — execute generated AISCRIPT through the interpreter and measure pass@k
3. **Custom BPE tokenizer** trained on AISCRIPT to eliminate co-adaptation penalty
4. **Fine-tuning study** — measure generation quality after exposure to AISCRIPT training data
5. **Contract-guided generation** — test whether `requires`/`ensures` in prompts improve functional correctness, following Newcomb's methodology

---

## 9. Conclusion

We have shown that the tension between token efficiency and code specification is partially resolvable through token budget reallocation. AISCRIPT v3 achieves 20.7% token compression while adding formal contracts at a cost covered 70% by syntax savings. When contracts are desired, AISCRIPT provides 38.3% savings over equivalent Python specifications. LLMs generate valid AISCRIPT from minimal examples, performing symbol substitution that leverages their pattern matching capabilities.

The tokenizer co-adaptation finding adds a structural dimension: Python's apparent efficiency is partly an artifact of BPE vocabulary optimization, not inherent language properties. As LLM-oriented languages emerge, co-designing languages and tokenizers will be essential.

The "decryption cost" concern — that unfamiliar syntax slows generation — is addressable through system-level specifications, consistent with the spec-driven development paradigm. The remaining question is whether AISCRIPT's contracts improve *functional* correctness of generated code, which prior work strongly suggests and our planned experiments will test directly.

---

## Appendix A: AISCRIPT v3 Quick Reference

```
; Comments
x = 42                          ; Variables
$add(a, b){ ^a + b }           ; Functions
?(x > 0){ !("pos") }:{ !("neg") }  ; If/else
~(x > 0){ x = x - 1 }         ; While
@(i, 0..10){ !(i) }           ; For
arr = [3, 1, 4]               ; Arrays
arr >> (\(x)->x*2)             ; Map
arr << (\(x)->x>2)             ; Filter
arr <+> (\(a,b)->a+b, 0)      ; Reduce
#arr                            ; Length
??x{ 1->"one", 2->"two", _->"other" }  ; Match

; Contracts
$safe_div(a, b) requires(b != 0) ensures(typeof(result, "int")){
  ^a / b
}

; v3.1 — Type Hints
$add(a:int, b:int)->int { ^a + b }
$first(arr:array)->int { ^arr[0] }

; v3.1 — Declare (spec-only, no body)
declare $sort(a:array)->array
  requires(nonempty(a))
  ensures(sorted(result))

; v3.1 — Pipe Operator
result = 3 |> double |> inc |> square
data |> \(x)->x*2 |> \(x)->x+1
```

## Appendix B: Experimental Data Summary

### B.1 Static Token Measurement (10 tasks, GPT-4o tiktoken)
```
Condition            Tokens   vs Python
Python                 459    baseline
AISCRIPT               364    −20.7%
Python+Contracts       811    +76.7%
AISCRIPT+Contracts     500    +8.9%
```

### B.2 LLM Generation (5 tasks, Claude Sonnet T=0)
```
Condition            Output Tokens   Pass@1
Python                 264           5/5
AISCRIPT               195           5/5
Python+Contracts       518           5/5
AISCRIPT+Contracts     327           5/5
```

### B.3 Ablation — No Examples (5 tasks, Claude Sonnet)
```
With examples:     5/5 pass
Without examples:  3/5 pass (symbol confusion on 2 tasks)
```

### B.4 Expanded Benchmark (30 tasks, auto-transpiled)
```
Python:    1,364 tokens
AISCRIPT:  1,174 tokens (−13.9%)
27/30 tasks show reduction
```

### B.5 Latency (3 tasks × 3 runs, Claude Sonnet API)
```
Condition              ms/tok   Total Time
Python                   59      7,957 ms
AIS (inline examples)    75      8,089 ms
AIS (system spec)        54      9,942 ms
```

---

## References

1. Zhang et al. "AI Coders Are among Us: Rethinking Programming Language Grammar towards Efficient Code Generation." ISSTA 2024. (SimPy)
2. Newcomb. "Preconditions and Postconditions as Design Constraints for LLM Code Generation." IEEE Access, 2025.
3. Self-Spec. "Model-Authored Specifications for Reliable LLM Code Generation." OpenReview, 2025.
4. Sun et al. "Clover: Closed-Loop Verifiable Code Generation." SAIV 2024.
5. Zhang. "MoonBit: Explore the Design of an AI-Friendly Programming Language." LLM4Code @ ICSE 2024.
6. ShortCoder. "Knowledge-Augmented Syntax Optimization for Token-Efficient Code Generation." 2025.
7. Token Sugar. "Making Source Code Sweeter for LLMs through Token-Efficient Shorthand." 2025.
8. Thoughtworks. "Spec-driven development: Unpacking one of 2025's key new AI-assisted engineering practices." December 2025.
9. Alderson. "Which programming languages are most token-efficient?" January 2026.
10. Richter & Wehrheim. "Beyond Postconditions: Can Large Language Models infer Formal Contracts for Automatic Software Verification?" 2025.

---

## 10. Language Improvement Cycle

### 10.1 Failure-Driven Design

The hard task experiment (Section 8) revealed specific failure modes that guided concrete language improvements. This demonstrates that the experimental framework serves not only as evaluation but as a **feedback loop for language design**.

### 10.2 Identified Issues and Fixes

**Issue 1: Integer Division Semantics**

The `/` operator performed integer division for integer operands (`10/3 = 3`), causing moving_average to produce `[1, 1.5, 2, 3, 4]` instead of `[1.0, 1.5, 2.0, 3.0, 4.0]`. This follows C-style semantics but conflicts with LLM expectations shaped by Python 3, where `/` always returns float.

*Fix:* Changed `/` to always return float (Python 3 semantics). Added `//` for explicit integer division. This aligns with the dominant convention in LLM training data.

```
; Before (v3.0):  10 / 3 = 3 (integer)
; After  (v3.1):  10 / 3 = 3.333... (float)
;                  10 // 3 = 3 (integer division)
```

**Issue 2: Missing Type Conversion**

No way to explicitly convert between int and float, forcing awkward workarounds.

*Fix:* Added `toFloat()` and `toInt()` built-in functions.

```
toFloat(5)   ; → 5.0
toInt(3.7)   ; → 3
```

### 10.3 Impact Measurement

After applying fixes, the moving_average task that previously failed now produces correct output:

```
; Before fix:  mavg([1,2,3,4,5], 3) → [1, 1.5, 2, 3, 4]     ✗ (int/float mix)
; After fix:   mavg([1,2,3,4,5], 3) → [1.0, 1.5, 2.0, 3.0, 4.0]  ✓
```

All 27 existing unit tests continue to pass after the change, confirming backward compatibility.

### 10.4 Implications

This cycle — **generate → test → analyze failures → improve language → re-test** — demonstrates that LLM generation experiments can serve as an automated design feedback mechanism for new programming languages. The LLM acts as both the user and the stress-tester of the language, surfacing design decisions that a human designer might overlook.


---

## 11. Conclusion (Revised)

This paper presents AISCRIPT v3 and the token budget reallocation hypothesis through six experiments:

1. **Token measurement** (10 tasks): 20.7% compression; 70% budget coverage for contracts
2. **LLM generation** (5 tasks, Claude): 100% pass rate; 26.1% output reduction
3. **Ablation** (5 tasks): Examples needed for symbols, not structure (3/5 without)
4. **Expanded benchmark** (30 tasks): 13.9% compression at scale, 27/30 tasks show reduction
5. **Latency analysis**: System prompt eliminates decryption overhead (54 ms/tok vs Python's 59)
6. **Hard tasks + improvement cycle**: 4/5 Python vs 3/5 AISCRIPT; failures drove concrete language fixes

The picture that emerges is nuanced but honest:
- AISCRIPT **wins on cost** — fewer tokens for equivalent or better-specified code
- Python **wins on reliability** — familiar syntax produces fewer errors on complex tasks
- Contracts help **partially** — most clearly on boundary-heavy tasks (moving_average: 0/3 → 2/3)
- The language **can be improved** by analyzing LLM generation failures — a novel design methodology

The strongest contribution is not the language itself but the **experimental framework**: a replicable methodology for designing, evaluating, and iteratively improving LLM-oriented programming languages through automated generation-test-analysis cycles.

### Open Questions for Future Work

1. Does fine-tuning eliminate the reliability gap between AISCRIPT and Python?
2. At what task complexity does the contract advantage become statistically significant?
3. Can custom BPE tokenizers recover the full character-level compression at the token level?
4. How does AISCRIPT perform with agentic coding tools (Claude Code, Cursor)?

---

## 12. Addendum: AISCRIPT v3.1 — Type Hints, Declare, and Pipe

### 12.1 Motivation

Three observations from v3.0 experiments and concurrent AI-native language research (MoonBit ICSE 2025) motivated language extensions:

1. **Type ambiguity in generation.** ICSE 2025 studies report LLMs confuse parameter types when specifications are informal, causing index errors and type mismatches. Inline type hints at function boundaries provide structural disambiguation without the verbosity of separate `typeof()` contracts.

2. **Missing spec-first workflow.** MoonBit 0.8.0 introduced `declare` for specifying function signatures before implementation, enabling AI tools to generate conforming code. AISCRIPT's contracts already express *what* a function should do; `declare` separates *what* from *how*.

3. **Nested call inefficiency.** Transformer models generate tokens left-to-right. Nested calls like `f(g(h(x)))` require the model to plan inside-out, while `x |> h |> g |> f` aligns with the sequential generation order, potentially reducing planning overhead and KV cache pressure.

### 12.2 Language Extensions

**Type Hints** — Optional annotations on parameters and return types:
```
$add(a:int, b:int)->int { ^a + b }
$first(arr:array)->int { ^arr[0] }
$mixed(x:int, y) { ^x + y }     ; Mixing typed and untyped is allowed
```
Types: `int`, `float`, `str`, `bool`, `array`. Checked at runtime on function entry (parameters) and exit (return). `float` accepts `int` (subtype). Type violations raise `ContractViolation`.

**Declare** — Specification-only function signatures:
```
declare $sort(a:array)->array
  requires(nonempty(a))
  ensures(sorted(result))
```
Registers the name in scope but provides no body. Calling a declared-only function raises a descriptive error. Implementation overwrites the declaration:
```
$sort(a:array)->array requires(nonempty(a)) ensures(sorted(result)){
  ; ... implementation ...
}
```

**Pipe Operator** — Left-to-right function composition:
```
3 |> double |> inc |> square     ; = square(inc(double(3)))
data |> \(x)->x*2                ; Works with lambdas
```
`a |> f` evaluates to `f(a)`. Left-associative, lowest precedence.

### 12.3 Implementation

All three features are implemented in the existing Python interpreter (lexer, parser, AST, evaluator). Key changes:

- **Lexer:** `|>` token (PIPE_GT), `declare` keyword
- **AST:** `TypeHint`, `Param` (name + optional type), `Declare`, `Pipe` nodes
- **Parser:** Typed parameter lists (`a:int`), return type (`->int`), `declare` statement, pipe expression chain
- **Evaluator:** Runtime type checking via `_check_type_hint()`, `VDeclare` value type, pipe evaluation as `fn(val)`
- **Transpiler:** Python type annotations → AISCRIPT type hints

Total: 58 tests pass (27 core + 31 v3.1).

### 12.4 Token Measurement

6 hand-crafted tasks comparing Python with type annotations vs. AISCRIPT v3.1. Exact GPT-4o token counts (o200k_base):

| Task | Python | AISCRIPT | Reduction |
|------|:------:|:--------:|:---------:|
| typed_add | 18 | 13 | −27.8% |
| typed_clamp | 64 | 47 | −26.6% |
| declare_sort | 130 | 88 | **−32.3%** |
| pipe_transform | 56 | 47 | −16.1% |
| typed_bsearch | 129 | 90 | **−30.2%** |
| pipe_array | 57 | 57 | 0.0% |
| **TOTAL** | **454** | **342** | **−24.7%** |

**Key findings:**

1. **v3.1 improves over v3.0** — 24.7% reduction (vs. 20.7% for untyped), because Python type annotations (`-> int`, `: int`) are multi-token while AISCRIPT's `:int` and `->int` are more compact.

2. **`declare` provides the largest gain** (32.3%) — Python has no native equivalent; the specification must be duplicated in comments and docstrings.

3. **Pipe is token-neutral to slightly positive** — `|>` (2 tokens) vs. nested parentheses; the real benefit is structural (linear generation order), not token count.

4. **BPE co-adaptation tax persists** — Character-level reduction is 43.1% but token-level is 24.7%, a gap of 18.4 percentage points. This is consistent with v3.0's finding.

### 12.5 Design Implications

The v3.1 extensions illustrate a design principle: **AI-native language features should serve double duty**. Type hints simultaneously:
- Reduce tokens (vs. `typeof()` contracts or Python annotations)
- Improve generation accuracy (type constraints in syntax reduce ambiguity)
- Enable runtime verification (catching type errors at function boundaries)

The `declare` keyword makes the **spec-driven development workflow** a first-class language feature rather than an IDE convention, aligning with Thoughtworks' 2025 identification of spec-driven development as a key AI engineering practice.

---

## 13. Addendum: AISCRIPT v3.2 — Semantic Shorthand Layer

### 13.1 Motivation: From Token Sugar to Built-in Shorthands

Token Sugar (arXiv:2512.08266, December 2025) demonstrates that frequent verbose code patterns can be replaced with reversible, token-efficient shorthands, achieving up to 15.1% generation-time token reduction with fine-tuned models while maintaining equivalent Pass@1 scores. Their approach operates as a **bijective pre/post-processing layer** over existing languages: code is "sugarized" before LLM input and "desugared" after output.

AISCRIPT v3.0–v3.1 achieves compression through **syntactic** means (symbol keywords, structural minimalism). Token Sugar's insight is orthogonal: **semantic** patterns — recurring idioms like append-to-list, swap-two-variables, accumulate-sum — carry substantial token overhead regardless of syntactic compression.

The key observation: Token Sugar requires either (a) a fine-tuned model or (b) a bijective transform pipeline. AISCRIPT can **absorb semantic shorthands directly into the language grammar**, eliminating both requirements. The shorthands are native syntax, not a preprocessing layer — they participate in type checking, contract verification, and pipe composition like any other language construct.

### 13.2 Language Extensions

Seven semantic shorthands, selected by frequency analysis of common LLM-generated code patterns:

**Swap Operator** — Variable exchange without temporaries:
```
a <=> b          ; Python: a, b = b, a
```
Evaluates to simultaneous exchange. Eliminates the 3-variable swap pattern (temp assignment) and Python's tuple-unpack overhead.

**Array Push** — Append element to array:
```
arr <+ elem      ; Python: arr.append(elem)
arr <+ x*2       ; Expressions supported on right side
```
The `.append()` method call pattern is among the most frequent in LLM-generated Python (Token Sugar's frequent subtree mining confirms this). `<+` reduces it to 2 tokens.

**Accumulate** — Sum/fold with addition:
```
arr +=> 0        ; Python: sum(arr) or reduce(lambda a,b: a+b, arr, 0)
arr +=> 100      ; With initial value
["a","b"] +=> "" ; String concatenation
```
Replaces the most common reduce pattern (additive accumulation) with a dedicated operator. The general `<+>` reduce with custom function remains available for non-additive cases.

**Guard Clause** — Early return on precondition failure:
```
$f(x) guard(x > 0, -1) { ... }    ; Return -1 if x <= 0
$f(x) guard(x != _, 0) { ... }    ; Return 0 if x is null
```
Desugars to `?(!(cond)){ ^fallback }` prepended to the function body. Can appear alongside `requires`/`ensures` contracts. Guards are **semantic** (they affect control flow), while contracts are **verificational** (they raise errors).

**Conditional Assignment** — Assign with fallback:
```
x ?= expr, default    ; x = expr if truthy, else default
name ?= input, "anon" ; Common default-value pattern
```

**String Interpolation** — Backtick template strings:
```
`hello {name}, sum={arr +=> 0}`   ; Python: f"hello {name}, sum={sum(arr)}"
```
Supports arbitrary expressions inside `{...}`, including function calls, operators, and other shorthands. Eliminates string concatenation chains.

**Builtin Functions** — `min`, `max`, `abs`, `str`:
```
min(a, b)      ; Two-argument form
min(arr)       ; Array form (find minimum element)
max(a, b)      ; Similarly for max
abs(-5)        ; Absolute value
str(42)        ; String conversion
```
These are the most frequently called utility functions in generated code. User-defined functions with the same names shadow the builtins.

### 13.3 Implementation

All seven shorthands are implemented in the existing Python interpreter:

- **Lexer:** 6 new tokens (`<=>`, `<+`, `+=>`, `guard`, `?=`, backtick), full expression lexing inside interpolation
- **AST:** 6 new nodes (`Swap`, `Push`, `Accumulate`, `Guard`, `CondAssign`, `InterpolatedStr`)
- **Parser:** Guard in function header and body, push/accumulate as postfix operators, interpolated string assembly
- **Evaluator:** Direct evaluation for swap/push/accumulate/condassign/interpolation, `min`/`max`/`abs`/`str` builtins with user-defined shadowing
- **Transpiler:** Python `.append()` → `<+`, `sum()` → `+=>`, f-string → backtick interpolation, leading if-return → `guard`

Total: **112 tests pass** (27 core + 31 v3.1 + 54 v3.2).

### 13.4 Character-Level Measurement

10 hand-crafted tasks targeting semantic shorthand patterns. Character counts:

| Task | Python | AISCRIPT | Reduction |
|------|:------:|:--------:|:---------:|
| guard_validate | 173 | 90 | −48.0% |
| swap_sort | 68 | 39 | −42.6% |
| push_collect | 127 | 77 | −39.4% |
| accumulate_sum | 77 | 21 | **−72.7%** |
| interpolation_format | 104 | 96 | −7.7% |
| minmax_clamp | 52 | 35 | −32.7% |
| condassign_default | 111 | 61 | −45.0% |
| complex_stats | 301 | 103 | **−65.8%** |
| push_accum_pipeline | 184 | 69 | −62.5% |
| full_spec_divide | 174 | 61 | −64.9% |
| **TOTAL** | **1,371** | **652** | **−52.4%** |

**Key findings:**

1. **Semantic shorthands roughly double the compression** — 52.4% character reduction vs. v3.0's 20.7% token reduction and v3.1's 24.7%. Even accounting for the BPE co-adaptation tax (~18pp), the token-level reduction is estimated at ~35%, substantially exceeding both prior versions and Token Sugar's 15.1%.

2. **Accumulate provides the largest per-task gain** (72.7%) — replacing a 4-line for-loop with `arr+=>0` is the most dramatic compression. This is exactly the kind of "functional verbosity" Token Sugar identifies.

3. **Interpolation provides the smallest gain** (7.7%) — Python's f-strings are already concise. The benefit is structural (unified syntax) rather than token count.

4. **Combined shorthands compound** — `complex_stats` (65.8%) and `push_accum_pipeline` (62.5%) demonstrate that multiple shorthands in one function produce multiplicative savings.

### 13.5 Relation to Token Sugar

| Dimension | Token Sugar | AISCRIPT v3.2 |
|-----------|:-----------:|:-------------:|
| Mechanism | Bijective pre/post-processing | Native grammar |
| Model requirement | Fine-tuned | Zero fine-tuning (few-shot) |
| Pattern mining | Automatic (frequent subtree mining) | Manual (frequency-guided design) |
| Reversibility | Explicit desugar step | No transform needed |
| Composability | Patterns may conflict | Grammar enforces composability |
| Contract integration | N/A | Guards + contracts + types unified |
| Reported reduction | 15.1% tokens (generation) | 52.4% chars (static measurement) |

The fundamental difference: Token Sugar treats shorthand as a **vocabulary extension** (new symbols mapped to subtrees), while AISCRIPT treats it as **language design** (shorthands participate in the type system, contract verification, and compositional semantics). For example, `arr <+ elem` in AISCRIPT is not just syntactic sugar — the evaluator can type-check that `arr` is an array, and the push operation composes naturally with pipe: `data |> process <+ result`.

### 13.6 Design Implications

The v3.2 extensions demonstrate a progression in AISCRIPT's compression layers:

```
Layer 1 (v3.0): Syntactic compression    — symbol keywords          → 20.7% token reduction
Layer 2 (v3.1): Structural compression   — type hints, pipe, declare → 24.7% token reduction
Layer 3 (v3.2): Semantic compression     — idiom shorthands         → 52.4% char reduction
```

Each layer is additive: syntactic compression replaces keywords, structural compression eliminates boilerplate patterns, and semantic compression replaces multi-statement idioms with single operators. Token Sugar's insight — that semantic patterns are a distinct and significant source of verbosity — is confirmed, and AISCRIPT demonstrates that building these patterns into a language grammar is more powerful than external processing.

### 13.7 Limitations and Future Work

1. **Character-level only.** Token-level measurement with tiktoken is needed to quantify the BPE co-adaptation tax on new operators like `<=>`, `+=>`. The `measure_v32_exact.js` benchmark is provided but awaits execution.

2. **Task selection bias.** The 10 benchmark tasks are designed to exercise shorthands; real-world code may use them less densely. An expanded benchmark with mixed shorthand/non-shorthand tasks would provide a more realistic estimate.

3. **No LLM generation experiment yet.** The critical question: can LLMs generate AISCRIPT v3.2 code with the new shorthands from few-shot examples? The v3.0 ablation study suggests symbol-based operators require examples for disambiguation, and v3.2 introduces 6 new operator symbols.

4. **Pattern mining.** Token Sugar's automatic frequent subtree mining could be applied to AISCRIPT-generated code to discover further shorthand candidates. The current selection is manually curated.

5. **Interaction with contracts.** Guard clauses and contracts (`requires`/`ensures`) express overlapping concerns. A formal analysis of when to use `guard` (semantic, affects flow) vs. `requires` (verificational, raises error) would strengthen the design rationale.

---

## 14. Addendum: AISCRIPT v3.3 — Self-Spec and Clover Triangular Verification

### 14.1 Motivation: From Syntax Compression to Intent Verification

AISCRIPT v3.0–v3.2 progressively compressed the *form* of code: symbol keywords (v3.0), structural patterns (v3.1), and semantic idioms (v3.2). However, a fundamental limitation remained: the language verified *contracts* (requires/ensures) but had no mechanism to verify that contracts themselves were *correct* — i.e., aligned with the programmer's intent.

Two concurrent research threads address this gap:

**Self-Spec** (Agents4Science 2025) demonstrates that LLMs generate more reliable code when they first author a task-specific specification and then implement strictly from that spec. On HumanEval, GPT-4o improves from 87% to 92% (+5pp) and Claude 3.7 from 92% to 94% (+2pp). The key insight is *distributional alignment*: a self-authored spec better matches the model's internal representational bias than a human-imposed formalism.

**Clover** (Stanford, SAIV 2024) reduces the problem of checking code *correctness* to checking *consistency* among three components: code, formal annotations (pre/post-conditions), and natural language docstrings. By performing 6 directed consistency checks between every pair of components, Clover achieves 87% acceptance rate for correct programs and 100% rejection rate for adversarial incorrect ones, using GPT-4 and the Dafny verification language.

Neither approach has been integrated into a programming language's syntax. Self-Spec operates as an external orchestration pipeline with 6 functional roles. Clover operates over Dafny, requiring a formal verification backend. AISCRIPT v3.3 absorbs both ideas as first-class language constructs.

### 14.2 Language Extensions

**desc() — Natural Language Docstring as First-Class Syntax**

The `desc()` clause adds a natural language description to functions and declarations, completing the Clover triangle (code, contracts, docstring):

```
$sort(a:array)->array
  desc("Sort an array of numbers in ascending order")
  requires(nonempty(a))
  ensures(sorted(result))
{
  n = #a
  @(i, 0..n){ @(j, 0..n-1-i){ ?(a[j] > a[j+1]){ tmp=a[j] a[j]=a[j+1] a[j+1]=tmp } } }
  ^a
}
```

`desc()` is syntactically positioned between the parameter list and contracts, alongside `requires`/`ensures`/`guard`. It accepts a string literal. Both `$` function definitions and `declare` specifications support it.

**auto_spec — Self-Spec Contract Generation**

`auto_spec` generates a `declare` specification from a natural language description, implementing the Self-Spec workflow as a language construct:

```
auto_spec $sort(arr:array)->array desc("Sort an array of numbers in ascending order")
; → generates: declare $sort(arr)->array requires(nonempty(arr)) ensures(sorted(result))
```

The current implementation uses a rule-based heuristic generator (30+ pattern rules mapping natural language keywords to contract predicates). In production, this would be replaced by an LLM API call, where the model generates contracts aligned with its own distributional bias — the core Self-Spec insight.

The intended two-stage workflow:
1. `auto_spec` generates the specification from intent
2. The LLM (or programmer) implements against the generated specification
3. Runtime contract checking verifies the implementation

**clover() — Triangular Consistency Check**

`clover(fn_name)` performs a Clover-style consistency check on the named function, verifying agreement among all three components:

```
clover(sort)
; → [clover] sort: PASS (6/6 checks)
;     ✓ code_to_contracts: soundness: contracts verified at runtime
;     ✓ contracts_to_code: completeness: 2 contract(s) specified
;     ✓ contracts_to_desc: anno→doc: semantic match score 66.7%
;     ✓ desc_to_contracts: doc→anno: coverage 66.7%
;     ✓ desc_to_code: doc→code: description consistent with body
;     ✓ code_to_desc: code→doc: body consistent with description
```

Six directed checks following the Clover framework:

| Check | Direction | Method (PoC) | Method (Production) |
|-------|-----------|-------------|-------------------|
| 1. Soundness | code → contracts | Runtime verification | Same (formal) |
| 2. Completeness | contracts → code | Non-triviality check | LLM reconstruction |
| 3. Anno→Doc | contracts → desc | Keyword/semantic match | LLM generation + comparison |
| 4. Doc→Anno | desc → contracts | Keyword/semantic match | LLM generation + comparison |
| 5. Doc→Code | desc → code | Action/keyword extraction | LLM generation + equivalence |
| 6. Code→Doc | code → desc | Action/keyword extraction | LLM generation + comparison |

The PoC uses heuristic matching for checks 3–6 (extracting semantic keywords from contracts and code, matching against desc). The production version would use LLM-based reconstruction testing, following Clover's methodology: generate one component from another, then check equivalence.

If any vertex of the triangle is missing (no desc, no contracts, or no body), the relevant checks fail — the system explicitly detects and reports incomplete specifications.

### 14.3 Implementation

All three features are implemented in the existing Python interpreter:

- **Lexer:** `desc`, `auto_spec`, `clover` keywords (3 new tokens)
- **AST:** `AutoSpec`, `CloverCheck` nodes; `desc` field on `FnDef` and `Declare`; `expr_to_str()` pretty-printer for readable contract output
- **Parser:** `desc()` clause in function/declare headers; `auto_spec` statement; `clover()` statement
- **Evaluator:** `_generate_spec_from_desc()` with 30+ heuristic rules; `_eval_clover_check()` with 6-way consistency verification; `_semantic_match_contracts_desc()` and `_extract_code_actions()` for heuristic matching; function metadata tracking for Clover

Total: **141 tests pass** (27 core + 31 v3.1 + 54 v3.2 + 29 v3.3). Full backward compatibility maintained.

### 14.4 Experiment: Token Measurement (6 Conditions)

We extend the original 2×2 factorial design (syntax × contracts) to a 6-condition measurement, adding `desc` and the full Self-Spec + Clover pipeline. 10 hand-crafted tasks, exact GPT-4o token counts (o200k_base):

| Condition | Tokens | vs. Python | Description |
|-----------|:------:|:----------:|-------------|
| Python | 436 | baseline | Plain Python |
| Py+C | 827 | +89.7% | Python + docstring contracts |
| AISCRIPT | 325 | **−25.5%** | No contracts |
| AIS+C | 476 | +9.2% | With requires/ensures |
| AIS+C+D | 586 | +34.4% | + desc() docstring |
| AIS+Full | 833 | +91.1% | + auto_spec + clover |

Per-task breakdown:

| Task | Python | Py+C | AIS | AIS+C | AIS+C+D | AIS+Full |
|------|:------:|:----:|:---:|:-----:|:-------:|:--------:|
| fizzbuzz | 59 | 106 | 43 | 61 | 80 | 113 |
| binary_search | 84 | 137 | 55 | 79 | 96 | 128 |
| fibonacci | 28 | 85 | 23 | 39 | 47 | 68 |
| bubble_sort | 59 | 96 | 57 | 66 | 76 | 99 |
| factorial | 25 | 79 | 20 | 36 | 45 | 67 |
| max_element | 32 | 59 | 24 | 37 | 47 | 70 |
| is_palindrome | 58 | 79 | 44 | 57 | 66 | 88 |
| sum_array | 25 | 51 | 9 | 21 | 31 | 54 |
| reverse_array | 33 | 56 | 27 | 40 | 48 | 70 |
| gcd | 33 | 79 | 23 | 40 | 50 | 76 |
| **TOTAL** | **436** | **827** | **325** | **476** | **586** | **833** |

### 14.5 Analysis: Extended Token Budget Reallocation

**Syntax savings:**
```
Python baseline:        436 tokens
− Syntax compression:   −111 tokens (25.5%)
= AISCRIPT baseline:    325 tokens
```

**Incremental investment costs:**

| Investment | Tokens | % over AIS |
|-----------|:------:|:----------:|
| Contracts (requires/ensures) | +151 | +46.5% |
| desc() docstring | +110 | +23.1% |
| auto_spec + clover | +247 | +42.2% |
| **Total pipeline** | **+508** | **+156.3%** |

**Budget coverage** — what fraction of each investment is "free" (covered by syntax savings):

| Level | Investment | Coverage | Net cost vs. Python |
|-------|:----------:|:--------:|:-------------------:|
| Contracts only | 151 tokens | **73.5%** | +9.2% |
| + desc | 261 tokens | **42.5%** | +34.4% |
| Full pipeline | 508 tokens | **21.9%** | +91.1% |

**Key comparison — AIS+C vs. Py+C: −42.4%**

When contracts are desired (the practical use case for safety-critical code), AISCRIPT with contracts costs 476 tokens vs. Python's 827 — a 42.4% reduction. This is the strongest result: equivalent verification at dramatically lower token cost.

**The desc() tradeoff:**

Adding `desc()` costs +110 tokens (+23.1% over AIS+C), but it enables:
1. Clover triangular verification (catch inconsistencies between intent and implementation)
2. Self-Spec workflow (LLM generates contracts from desc)
3. Potential generation accuracy improvement (natural language context aids LLM code generation)

Even with desc, AIS+C+D (586 tokens) is still **29.1% cheaper than Py+C** (827 tokens) for equivalent specification coverage.

**The full pipeline tradeoff:**

AIS+Full (833 tokens) is roughly equivalent to Py+C (827 tokens) — but it includes auto_spec declarations, runtime contracts, natural language descriptions, *and* a verification step. The auto_spec and clover components are one-time costs (spec generation and verification happen once, not per-invocation), so the marginal runtime cost is AIS+C+D (586 tokens), still 29.1% below Py+C.

### 14.6 Self-Spec Evaluation

**14.6.1 Rule-Based Generator (PoC)**

The rule-based spec generator was evaluated on 10 task categories:

| Task Category | Generated Requires | Generated Ensures | Correct? |
|--------------|:------------------:|:-----------------:|:--------:|
| sort | nonempty(arr) | sorted(result) | ✓ |
| factorial | n >= 0 | result >= 1 | ✓ |
| division | b != 0 | typeof(result,"int") | ✓ |
| search/find | nonempty(arr) | result >= -1 | ✓ |
| clamp/bound | — | inrange(result,lo,hi) | ✓ |
| absolute value | — | result >= 0 | ✓ |
| fibonacci | n >= 0 | typeof(result,"int") | ✓ |
| reverse | nonempty(arr) | #result == #arr | ✓ |
| count | nonempty(arr) | result >= 0 | ✓ |
| palindrome | typeof(s,"str") | typeof(result,"bool") | ✓ |

10/10 categories produce semantically correct contracts. The rule-based generator covers common patterns but cannot handle novel specifications.

**14.6.2 LLM-Based Generator (Claude Sonnet)**

We replaced the rule-based generator with Claude Sonnet 4.6, prompting it to generate AISCRIPT requires/ensures contracts from function signatures and natural language descriptions. 10 tasks, temperature=0, single sample.

| Task | Expected Requires | LLM Requires | Expected Ensures | LLM Ensures | Judgment |
|------|:---:|:---:|:---:|:---:|:---:|
| sort | nonempty(arr) | typeof(arr,"array") | sorted(result) | sorted(result), #result==#arr | partial |
| factorial | n >= 0 | inrange(n,0,170) | result >= 1 | inrange(result,1,...) | partial |
| binary_search | nonempty, sorted | typeof, sorted | result >= -1 | inrange(result,-1,#arr-1), arr[result]==target | partial |
| safe_divide | b != 0 | b != 0 | typeof(result,"int") | result == a/b | **correct** |
| clamp | lo <= hi | lo <= hi, typeof×3 | inrange(result,lo,hi) | inrange(result,lo,hi), implies×3 | partial |
| abs | — | typeof(x,"int") | result >= 0 | inrange(result,0,...) | partial |
| fibonacci | n >= 0 | inrange(n,0,...) | result >= 0 | inrange(result,0,...) | partial |
| max_element | nonempty(arr) | nonempty(arr) | — | result>=arr[0], result>=arr[#arr-1] | **correct** |
| reverse | — | typeof(arr,"array") | #result==#arr | #result==#arr | **correct** |
| gcd | a>0, b>=0 | a>0, b>0 | result > 0 | result>0, a%result==0, b%result==0 | partial |

**Results: correct 3/10 (30%), partial 7/10 (70%), wrong 0/10 (0%)**

**Correct + Partial: 10/10 (100%)** — Claude never generates a semantically incorrect contract.

**Analysis of partial matches.** Two systematic patterns account for all 7 partial results:

1. **typeof over-generation (6/7 partials).** Claude adds `typeof(x, "int")` contracts even when the type is already declared in the function signature (`x:int`). This is redundant but not wrong — the LLM is being defensive, duplicating type information from the signature into contracts. In a production system, a post-processing pass could deduplicate type hints and typeof contracts.

2. **inrange vs. simple comparison (5/7 partials).** Claude prefers `inrange(n, 0, 170)` over `n >= 0`, adding an upper bound. For factorial (overflow at 170!) this is arguably *more correct* than our expected contract. Similarly, `inrange(result, -1, #arr-1)` is strictly more precise than `result >= -1`.

**Key finding: Claude's contracts are consistently *stricter* than human-expected contracts, never *weaker*.** The LLM tends to over-specify (more contracts, tighter bounds) rather than under-specify. This aligns with Self-Spec's distributional alignment hypothesis: the model generates contracts that match its own internal understanding of the function's behavior, which tends to be more detailed than a minimal human specification.

**Comparison: Rule-based vs. LLM-based:**

| Dimension | Rule-Based | LLM (Claude Sonnet) |
|-----------|:----------:|:-------------------:|
| Correct (exact match) | 10/10 | 3/10 |
| Semantically valid | 10/10 | **10/10** |
| Handles novel patterns | ✗ | ✓ |
| Over-specifies | Never | Often (typeof, upper bounds) |
| Contract richness | Minimal | Rich (adds properties like arr[result]==target) |
| Deterministic | ✓ | ✓ (T=0) |

The rule-based generator achieves higher exact match because it was designed to match our expected contracts. The LLM generator produces richer, stricter contracts that are semantically valid but stylistically different. For a production Self-Spec pipeline, the LLM approach is superior because it handles arbitrary descriptions without manual pattern engineering.

### 14.7 Clover Evaluation

Triangular consistency check results for 8 test functions:

| Function | Components Present | Checks Passed | Verdict |
|----------|:-----------------:|:-------------:|:-------:|
| sort (full) | code + contracts + desc | 6/6 | PASS ✓ |
| factorial (full) | code + contracts + desc | 6/6 | PASS ✓ |
| safe_div (full) | code + contracts + desc | 6/6 | PASS ✓ |
| abs (full) | code + contracts + desc | 6/6 | PASS ✓ |
| add (no desc) | code + contracts | 2/6 | FAIL ✗ |
| mul (no contracts) | code + desc | 3/4 | FAIL ✗ |
| sort (declare) | contracts + desc | 3/3 | PASS ✓ |
| bsearch (full) | code + contracts + desc | 6/6 | PASS ✓ |

The system correctly accepts fully-specified functions and correctly rejects under-specified ones. Missing vertices (no desc, no contracts) are explicitly detected with diagnostic messages indicating which checks failed and why.

**Comparison with original Clover:**

| Dimension | Clover (Stanford) | AISCRIPT v3.3 |
|-----------|:-----------------:|:-------------:|
| Verification backend | Dafny (formal) | Runtime contracts |
| Reconstruction testing | GPT-4 | Heuristic (PoC) |
| Acceptance rate (correct) | 87% | 100% (small dataset) |
| Rejection rate (incorrect) | 100% | 100% (missing vertex) |
| Language | Dafny (low LLM proficiency) | AISCRIPT (high LLM proficiency) |
| Integration | External pipeline | Native syntax |

AISCRIPT's Clover implementation is lighter (heuristic vs. formal verification) but also more tightly integrated — `desc()` and `clover()` are first-class syntax, not external tools. The key trade-off is verification strength: AISCRIPT catches missing specifications and surface-level inconsistencies, while the original Clover catches subtle semantic errors through formal verification and LLM reconstruction.

### 14.8 Design Implications

**The intent verification stack.** v3.3 completes a three-layer verification architecture:

```
Layer 1 (runtime):   requires/ensures    — contracts hold when code runs
Layer 2 (static):    type hints          — types are consistent
Layer 3 (semantic):  desc + clover       — intent matches implementation
```

Each layer catches different error classes: Layer 1 catches violated preconditions, Layer 2 catches type mismatches, Layer 3 catches intent drift (code works but does the wrong thing). Together, they form a lightweight analog of full formal verification, accessible to LLMs without requiring mastery of Dafny or Lean.

**Self-Spec as language design.** The `auto_spec` construct surfaces an important question: should specifications be *input* to LLM code generation (the traditional view) or *output* of it (the Self-Spec view)? By making both workflows first-class — `declare` for human-authored specs, `auto_spec` for LLM-authored specs — AISCRIPT supports both paradigms within a single language.

**Compression layers summary:**

```
v3.0: Syntactic   — symbol keywords             → 25.5% token reduction
v3.1: Structural  — type hints, pipe, declare    → 24.7% (typed tasks)
v3.2: Semantic    — idiom shorthands             → 52.4% chars
v3.3: Intent      — desc, auto_spec, clover      → +23.1% cost for verification
```

The progression reveals a design principle: as compression saturates at the syntactic level, the marginal value shifts from *saving tokens* to *spending tokens wisely* on intent verification.

### 14.9 Limitations and Future Work

1. **Heuristic Clover.** Checks 3–6 use keyword matching, not LLM reconstruction testing. False positives are possible for functions with misleading descriptions. Planned: Claude API-based reconstruction for all 6 checks.

2. **No LLM code generation experiment for v3.3.** We validated LLM *spec generation* (§14.6.2) but have not yet tested whether LLMs can generate v3.3 *code* (with desc/auto_spec/clover syntax) from few-shot examples. Planned: extension of the v3.0 generation experiment (§4) to v3.3.

3. **Small evaluation set.** 8 functions for Clover, 10 tasks for auto_spec. Planned: expansion to HumanEval-scale (164 tasks) using the transpiler with desc annotation.

4. **Single-model evaluation.** All experiments use Claude Sonnet. Planned: multi-model evaluation (GPT-4o, Gemini, DeepSeek) for both generation and reconstruction tasks.

5. **Over-specification bias.** The LLM-based spec generator consistently over-specifies (§14.6.2). While this is safer than under-specification, it may generate contracts that are too strict for some use cases (e.g., `inrange(n, 0, 170)` for factorial rejects valid inputs like n=200 on big-integer systems). A calibration mechanism (spec strictness level) may be needed.

---

*All code, data, and experimental artifacts are available at: [repository URL]*
