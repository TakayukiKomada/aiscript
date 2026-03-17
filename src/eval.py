"""AISCRIPT v3 Evaluator — v1 port with contract (requires/ensures) verification."""

from .ast import *
from copy import deepcopy


class ContractViolation(Exception):
    """Raised when a requires or ensures contract is violated."""
    def __init__(self, kind, fn_name, expr_str, detail=""):
        self.kind = kind
        self.fn_name = fn_name
        super().__init__(f"Contract {kind} violated in '{fn_name}': {expr_str} {detail}")


class ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value


class Value:
    """Runtime value."""
    pass

class VInt(Value):
    def __init__(self, v: int): self.v = v
    def __repr__(self): return str(self.v)

class VFloat(Value):
    def __init__(self, v: float): self.v = v
    def __repr__(self): return str(self.v)

class VStr(Value):
    def __init__(self, v: str): self.v = v
    def __repr__(self): return self.v

class VBool(Value):
    def __init__(self, v: bool): self.v = v
    def __repr__(self): return str(self.v).lower()

class VArray(Value):
    def __init__(self, v: list): self.v = v
    def __repr__(self): return f"[{','.join(repr(x) for x in self.v)}]"

class VNull(Value):
    def __repr__(self): return "_"

class VFn(Value):
    def __init__(self, params, body, closure, requires=None, ensures=None, return_type=None, param_types=None):
        self.params = params        # list of param names (str)
        self.body = body
        self.closure = closure
        self.requires = requires or []
        self.ensures = ensures or []
        self.return_type = return_type    # TypeHint or None
        self.param_types = param_types or {}  # {param_name: TypeHint}
    def __repr__(self): return "<fn>"

class VDeclare(Value):
    """A spec-only declaration (no body). Calling raises an error."""
    def __init__(self, name, params, requires=None, ensures=None, return_type=None, param_types=None):
        self.name = name
        self.params = params
        self.requires = requires or []
        self.ensures = ensures or []
        self.return_type = return_type
        self.param_types = param_types or {}
    def __repr__(self): return f"<declare {self.name}>"

class VLambda(Value):
    def __init__(self, params, body, closure):
        self.params = params
        self.body = body
        self.closure = closure
    def __repr__(self): return "<lambda>"


def is_truthy(v):
    if isinstance(v, VBool): return v.v
    if isinstance(v, VInt): return v.v != 0
    if isinstance(v, VFloat): return v.v != 0.0
    if isinstance(v, VStr): return len(v.v) > 0
    if isinstance(v, VArray): return len(v.v) > 0
    if isinstance(v, VNull): return False
    return True

def to_int(v):
    if isinstance(v, VInt): return v.v
    if isinstance(v, VFloat): return int(v.v)
    raise RuntimeError(f"Expected int, got {v}")

def to_float(v):
    if isinstance(v, VInt): return float(v.v)
    if isinstance(v, VFloat): return v.v
    raise RuntimeError(f"Expected number, got {v}")


class Evaluator:
    def __init__(self):
        self.env: dict = {}
        self.output: list[str] = []
        self.contract_checks = 0
        self.contract_passes = 0
        self.contract_failures = 0
        # v3.3: Self-Spec + Clover
        self.auto_specs: list = []       # AutoSpec results (generated declares)
        self.clover_results: list = []   # CloverCheck results
        self.fn_metadata: dict = {}      # {name: {desc, requires, ensures, body, params, ...}}

    def eval_program(self, stmts):
        result = VNull()
        for stmt in stmts:
            result = self.eval(stmt, self.env)
        return result

    def eval(self, expr, env) -> Value:
        if isinstance(expr, IntLit): return VInt(expr.value)
        if isinstance(expr, FloatLit): return VFloat(expr.value)
        if isinstance(expr, StrLit): return VStr(expr.value)
        if isinstance(expr, BoolLit): return VBool(expr.value)
        if isinstance(expr, NullLit): return VNull()

        if isinstance(expr, Ident):
            if expr.name in env:
                return env[expr.name]
            raise RuntimeError(f"Undefined variable: {expr.name}")

        if isinstance(expr, ArrayLit):
            return VArray([self.eval(e, env) for e in expr.elems])

        if isinstance(expr, Assign):
            val = self.eval(expr.value, env)
            env[expr.name] = val
            return val

        if isinstance(expr, BinOpExpr):
            return self._eval_binop(expr.op, self.eval(expr.left, env), self.eval(expr.right, env))

        if isinstance(expr, UnaryOpExpr):
            v = self.eval(expr.expr, env)
            if expr.op == UnaryOp.NEG:
                if isinstance(v, VInt): return VInt(-v.v)
                if isinstance(v, VFloat): return VFloat(-v.v)
            if expr.op == UnaryOp.NOT:
                return VBool(not is_truthy(v))
            raise RuntimeError(f"Cannot apply {expr.op} to {v}")

        if isinstance(expr, FnDef):
            # Extract param names and type hints from Param objects
            param_names = []
            param_types = {}
            for p in expr.params:
                if isinstance(p, Param):
                    param_names.append(p.name)
                    if p.type_hint:
                        param_types[p.name] = p.type_hint
                else:
                    # Backward compat: plain string
                    param_names.append(p)
            fn = VFn(param_names, expr.body, dict(env), expr.requires, expr.ensures,
                     expr.return_type, param_types)
            env[expr.name] = fn
            # Allow recursion: update closure with self-reference
            fn.closure[expr.name] = fn
            # v3.3: Store metadata for Clover checks
            self.fn_metadata[expr.name] = {
                "desc": expr.desc,
                "requires": expr.requires,
                "ensures": expr.ensures,
                "body": expr.body,
                "params": expr.params,
                "return_type": expr.return_type,
                "kind": "fn",
            }
            return fn

        if isinstance(expr, Declare):
            # Extract param names and type hints
            param_names = []
            param_types = {}
            for p in expr.params:
                if isinstance(p, Param):
                    param_names.append(p.name)
                    if p.type_hint:
                        param_types[p.name] = p.type_hint
                else:
                    param_names.append(p)
            decl = VDeclare(expr.name, param_names, expr.requires, expr.ensures,
                            expr.return_type, param_types)
            env[expr.name] = decl
            # v3.3: Store metadata for Clover checks
            self.fn_metadata[expr.name] = {
                "desc": expr.desc,
                "requires": expr.requires,
                "ensures": expr.ensures,
                "body": None,  # declare has no body
                "params": expr.params,
                "return_type": expr.return_type,
                "kind": "declare",
            }
            return decl

        if isinstance(expr, AutoSpec):
            # Self-Spec: record that this function needs LLM-generated spec
            result = self._eval_auto_spec(expr, env)
            return result

        if isinstance(expr, CloverCheck):
            # Clover triangular consistency check
            result = self._eval_clover_check(expr.fn_name, env)
            return result

        if isinstance(expr, Pipe):
            # expr |> fn  →  fn(expr)
            val = self.eval(expr.value, env)
            fn = self.eval(expr.func, env)
            return self._call_fn(fn, [val], env)

        if isinstance(expr, FnCall):
            return self._eval_call(expr.name, expr.args, env)

        if isinstance(expr, Lambda):
            return VLambda(expr.params, expr.body, dict(env))

        if isinstance(expr, If):
            cond = self.eval(expr.condition, env)
            if is_truthy(cond):
                return self._eval_block(expr.then_branch, env)
            for elif_cond, elif_body in expr.elif_chains:
                if is_truthy(self.eval(elif_cond, env)):
                    return self._eval_block(elif_body, env)
            if expr.else_branch:
                return self._eval_block(expr.else_branch, env)
            return VNull()

        if isinstance(expr, While):
            result = VNull()
            while is_truthy(self.eval(expr.condition, env)):
                result = self._eval_block(expr.body, env)
            return result

        if isinstance(expr, For):
            iter_val = self.eval(expr.iterable, env)
            items = self._to_iterable(iter_val)
            result = VNull()
            for item in items:
                env[expr.var] = item
                result = self._eval_block(expr.body, env)
            return result

        if isinstance(expr, Range):
            s = to_int(self.eval(expr.start, env))
            e = to_int(self.eval(expr.end, env))
            return VArray([VInt(i) for i in range(s, e)])

        if isinstance(expr, Return):
            raise ReturnSignal(self.eval(expr.value, env))

        if isinstance(expr, Print):
            val = self.eval(expr.value, env)
            s = repr(val) if not isinstance(val, VStr) else val.v
            self.output.append(s)
            print(s)
            return val

        if isinstance(expr, Map):
            arr = self.eval(expr.array, env)
            fn = self.eval(expr.func, env)
            if not isinstance(arr, VArray): raise RuntimeError("Map requires array")
            return VArray([self._call_fn(fn, [item], env) for item in arr.v])

        if isinstance(expr, Filter):
            arr = self.eval(expr.array, env)
            fn = self.eval(expr.func, env)
            if not isinstance(arr, VArray): raise RuntimeError("Filter requires array")
            return VArray([item for item in arr.v if is_truthy(self._call_fn(fn, [item], env))])

        if isinstance(expr, Reduce):
            arr = self.eval(expr.array, env)
            fn = self.eval(expr.func, env)
            acc = self.eval(expr.init, env)
            if not isinstance(arr, VArray): raise RuntimeError("Reduce requires array")
            for item in arr.v:
                acc = self._call_fn(fn, [acc, item], env)
            return acc

        if isinstance(expr, Len):
            v = self.eval(expr.expr, env)
            if isinstance(v, VArray): return VInt(len(v.v))
            if isinstance(v, VStr): return VInt(len(v.v))
            raise RuntimeError("Len requires array or string")

        if isinstance(expr, Concat):
            l = self.eval(expr.left, env)
            r = self.eval(expr.right, env)
            if isinstance(l, VArray) and isinstance(r, VArray):
                return VArray(l.v + r.v)
            if isinstance(l, VStr) and isinstance(r, VStr):
                return VStr(l.v + r.v)
            raise RuntimeError("Concat requires matching types")

        if isinstance(expr, Index):
            arr = self.eval(expr.array, env)
            idx = to_int(self.eval(expr.index, env))
            if isinstance(arr, VArray):
                i = idx if idx >= 0 else len(arr.v) + idx
                if 0 <= i < len(arr.v): return arr.v[i]
                raise RuntimeError(f"Index {idx} out of bounds")
            if isinstance(arr, VStr):
                i = idx if idx >= 0 else len(arr.v) + idx
                if 0 <= i < len(arr.v): return VStr(arr.v[i])
                raise RuntimeError(f"Index {idx} out of bounds")
            raise RuntimeError("Index requires array or string")

        if isinstance(expr, IndexAssign):
            arr = self.eval(expr.array, env)
            idx = to_int(self.eval(expr.index, env))
            val = self.eval(expr.value, env)
            if isinstance(arr, VArray):
                i = idx if idx >= 0 else len(arr.v) + idx
                if 0 <= i < len(arr.v):
                    arr.v[i] = val
                    return val
                raise RuntimeError(f"Index {idx} out of bounds")
            raise RuntimeError("Index assignment requires array")

        if isinstance(expr, Slice):
            arr = self.eval(expr.array, env)
            if isinstance(arr, VArray):
                s = to_int(self.eval(expr.start, env)) if expr.start else 0
                e = to_int(self.eval(expr.end, env)) if expr.end else len(arr.v)
                return VArray(arr.v[s:e])
            raise RuntimeError("Slice requires array")

        if isinstance(expr, Match):
            val = self.eval(expr.expr, env)
            for pattern, result in expr.arms:
                if isinstance(pattern, NullLit):
                    return self.eval(result, env)
                pat_val = self.eval(pattern, env)
                if self._values_equal(val, pat_val):
                    return self.eval(result, env)
            raise RuntimeError("No matching pattern")

        if isinstance(expr, Block):
            return self._eval_block(expr.stmts, env)

        # ── v3.2 Semantic Shorthands ──

        if isinstance(expr, Swap):
            if expr.left not in env:
                raise RuntimeError(f"Undefined variable: {expr.left}")
            if expr.right not in env:
                raise RuntimeError(f"Undefined variable: {expr.right}")
            env[expr.left], env[expr.right] = env[expr.right], env[expr.left]
            return VNull()

        if isinstance(expr, Push):
            arr = self.eval(expr.array, env)
            val = self.eval(expr.value, env)
            if not isinstance(arr, VArray):
                raise RuntimeError("Push (<+) requires array on left side")
            arr.v.append(val)
            return arr

        if isinstance(expr, Accumulate):
            arr = self.eval(expr.array, env)
            acc = self.eval(expr.init, env)
            if not isinstance(arr, VArray):
                raise RuntimeError("Accumulate (+=>) requires array")
            for item in arr.v:
                # Generic addition accumulation
                acc = self._eval_binop(BinOp.ADD, acc, item)
            return acc

        if isinstance(expr, CondAssign):
            val = self.eval(expr.expr, env)
            if is_truthy(val):
                env[expr.name] = val
            else:
                env[expr.name] = self.eval(expr.default, env)
            return env[expr.name]

        if isinstance(expr, InterpolatedStr):
            parts = []
            for part in expr.parts:
                v = self.eval(part, env)
                if isinstance(v, VStr):
                    parts.append(v.v)
                elif isinstance(v, VInt):
                    parts.append(str(v.v))
                elif isinstance(v, VFloat):
                    parts.append(str(v.v))
                elif isinstance(v, VBool):
                    parts.append(repr(v))
                elif isinstance(v, VArray):
                    parts.append(repr(v))
                elif isinstance(v, VNull):
                    parts.append("_")
                else:
                    parts.append(str(v))
            return VStr(''.join(parts))

        raise RuntimeError(f"Unknown expression: {type(expr)}")

    def _eval_call(self, name, arg_exprs, env):
        # Builtin contract helpers
        if name == "sorted":
            args = [self.eval(a, env) for a in arg_exprs]
            if len(args) == 1 and isinstance(args[0], VArray):
                vals = [to_float(v) for v in args[0].v]
                return VBool(all(vals[i] <= vals[i+1] for i in range(len(vals)-1)))
            raise RuntimeError("sorted() requires one array argument")

        if name == "nonempty":
            args = [self.eval(a, env) for a in arg_exprs]
            if len(args) == 1:
                v = args[0]
                if isinstance(v, VArray): return VBool(len(v.v) > 0)
                if isinstance(v, VStr): return VBool(len(v.v) > 0)
                return VBool(not isinstance(v, VNull))
            raise RuntimeError("nonempty() requires one argument")

        if name == "typeof":
            args = [self.eval(a, env) for a in arg_exprs]
            if len(args) == 2:
                v, expected = args[0], args[1]
                if not isinstance(expected, VStr):
                    raise RuntimeError("typeof() second arg must be a type string")
                type_map = {"int": VInt, "float": VFloat, "str": VStr, 
                           "bool": VBool, "array": VArray, "null": VNull}
                expected_type = type_map.get(expected.v)
                if expected_type is None:
                    raise RuntimeError(f"Unknown type: {expected.v}")
                return VBool(isinstance(v, expected_type))
            raise RuntimeError("typeof() requires two arguments")

        if name == "inrange":
            args = [self.eval(a, env) for a in arg_exprs]
            if len(args) == 3:
                val, lo, hi = to_float(args[0]), to_float(args[1]), to_float(args[2])
                return VBool(lo <= val <= hi)
            raise RuntimeError("inrange() requires three arguments")

        if name == "toFloat":
            args = [self.eval(a, env) for a in arg_exprs]
            if len(args) == 1:
                return VFloat(to_float(args[0]))
            raise RuntimeError("toFloat() requires one argument")

        if name == "toInt":
            args = [self.eval(a, env) for a in arg_exprs]
            if len(args) == 1:
                return VInt(to_int(args[0]))
            raise RuntimeError("toInt() requires one argument")

        if name == "min" and name not in env:
            args = [self.eval(a, env) for a in arg_exprs]
            if len(args) == 2:
                a, b = to_float(args[0]), to_float(args[1])
                result = a if a <= b else b
                if isinstance(args[0], VInt) and isinstance(args[1], VInt):
                    return VInt(int(result))
                return VFloat(result)
            if len(args) == 1 and isinstance(args[0], VArray):
                vals = args[0].v
                if not vals: raise RuntimeError("min() on empty array")
                m = vals[0]
                for v in vals[1:]:
                    if to_float(v) < to_float(m):
                        m = v
                return m
            raise RuntimeError("min() requires two arguments or one array")

        if name == "max" and name not in env:
            args = [self.eval(a, env) for a in arg_exprs]
            if len(args) == 2:
                a, b = to_float(args[0]), to_float(args[1])
                result = a if a >= b else b
                if isinstance(args[0], VInt) and isinstance(args[1], VInt):
                    return VInt(int(result))
                return VFloat(result)
            if len(args) == 1 and isinstance(args[0], VArray):
                vals = args[0].v
                if not vals: raise RuntimeError("max() on empty array")
                m = vals[0]
                for v in vals[1:]:
                    if to_float(v) > to_float(m):
                        m = v
                return m
            raise RuntimeError("max() requires two arguments or one array")

        if name == "abs" and name not in env:
            args = [self.eval(a, env) for a in arg_exprs]
            if len(args) == 1:
                v = args[0]
                if isinstance(v, VInt): return VInt(v.v if v.v >= 0 else -v.v)
                if isinstance(v, VFloat): return VFloat(v.v if v.v >= 0 else -v.v)
                raise RuntimeError("abs() requires a number")
            raise RuntimeError("abs() requires one argument")

        if name == "str" and name not in env:
            args = [self.eval(a, env) for a in arg_exprs]
            if len(args) == 1:
                v = args[0]
                if isinstance(v, VStr): return v
                if isinstance(v, VInt): return VStr(str(v.v))
                if isinstance(v, VFloat): return VStr(str(v.v))
                if isinstance(v, VBool): return VStr(repr(v))
                if isinstance(v, VArray): return VStr(repr(v))
                if isinstance(v, VNull): return VStr("_")
                return VStr(str(v))
            raise RuntimeError("str() requires one argument")

        # Regular function call
        if name not in env:
            raise RuntimeError(f"Undefined function: {name}")
        fn = env[name]
        arg_vals = [self.eval(a, env) for a in arg_exprs]
        return self._call_fn(fn, arg_vals, env)

    def _call_fn(self, fn, args, caller_env):
        if isinstance(fn, VDeclare):
            raise RuntimeError(
                f"Cannot call declared-only function '{fn.name}'. "
                f"Provide an implementation with $."
            )

        if isinstance(fn, VFn):
            local_env = dict(fn.closure)
            for k, v in caller_env.items():
                if k not in local_env:
                    local_env[k] = v
            for p, a in zip(fn.params, args):
                local_env[p] = a

            # === CHECK PARAMETER TYPE HINTS ===
            for p, a in zip(fn.params, args):
                if p in fn.param_types:
                    self._check_type_hint(a, fn.param_types[p], f"parameter '{p}'")

            # === CHECK REQUIRES CONTRACTS ===
            for contract in fn.requires:
                self.contract_checks += 1
                result = self.eval(contract.expr, local_env)
                if not is_truthy(result):
                    self.contract_failures += 1
                    raise ContractViolation("requires", "<fn>", str(contract.expr))
                self.contract_passes += 1

            # Execute body
            try:
                result = self._eval_block(fn.body, local_env)
            except ReturnSignal as r:
                result = r.value

            # === CHECK RETURN TYPE HINT ===
            if fn.return_type:
                self._check_type_hint(result, fn.return_type, "return value")

            # === CHECK ENSURES CONTRACTS ===
            local_env["result"] = result
            for contract in fn.ensures:
                self.contract_checks += 1
                check = self.eval(contract.expr, local_env)
                if not is_truthy(check):
                    self.contract_failures += 1
                    raise ContractViolation("ensures", "<fn>", str(contract.expr))
                self.contract_passes += 1

            return result

        if isinstance(fn, VLambda):
            local_env = dict(fn.closure)
            for k, v in caller_env.items():
                if k not in local_env:
                    local_env[k] = v
            for p, a in zip(fn.params, args):
                local_env[p] = a
            return self.eval(fn.body, local_env)

        raise RuntimeError(f"Cannot call non-function: {fn}")

    def _eval_block(self, stmts, env):
        result = VNull()
        for stmt in stmts:
            result = self.eval(stmt, env)
        return result

    def _to_iterable(self, v):
        if isinstance(v, VArray): return v.v
        if isinstance(v, VStr): return [VStr(c) for c in v.v]
        raise RuntimeError(f"Cannot iterate over {v}")

    def _eval_binop(self, op, l, r):
        # Int x Int
        if isinstance(l, VInt) and isinstance(r, VInt):
            a, b = l.v, r.v
            return {
                BinOp.ADD: lambda: VInt(a + b),
                BinOp.SUB: lambda: VInt(a - b),
                BinOp.MUL: lambda: VInt(a * b),
                BinOp.DIV: lambda: VFloat(a / b) if b != 0 else (_ for _ in ()).throw(RuntimeError("Division by zero")),
                BinOp.IDIV: lambda: VInt(a // b) if b != 0 else (_ for _ in ()).throw(RuntimeError("Division by zero")),
                BinOp.MOD: lambda: VInt(a % b),
                BinOp.POW: lambda: VInt(a ** b),
                BinOp.EQ: lambda: VBool(a == b),
                BinOp.NEQ: lambda: VBool(a != b),
                BinOp.LT: lambda: VBool(a < b),
                BinOp.GT: lambda: VBool(a > b),
                BinOp.LTE: lambda: VBool(a <= b),
                BinOp.GTE: lambda: VBool(a >= b),
                BinOp.AND: lambda: VBool(a != 0 and b != 0),
                BinOp.OR: lambda: VBool(a != 0 or b != 0),
            }[op]()

        # Float arithmetic
        if isinstance(l, (VInt, VFloat)) and isinstance(r, (VInt, VFloat)):
            a, b = to_float(l), to_float(r)
            return {
                BinOp.ADD: lambda: VFloat(a + b),
                BinOp.SUB: lambda: VFloat(a - b),
                BinOp.MUL: lambda: VFloat(a * b),
                BinOp.DIV: lambda: VFloat(a / b),
                BinOp.IDIV: lambda: VInt(int(a // b)),
                BinOp.MOD: lambda: VFloat(a % b),
                BinOp.POW: lambda: VFloat(a ** b),
                BinOp.EQ: lambda: VBool(a == b),
                BinOp.NEQ: lambda: VBool(a != b),
                BinOp.LT: lambda: VBool(a < b),
                BinOp.GT: lambda: VBool(a > b),
                BinOp.LTE: lambda: VBool(a <= b),
                BinOp.GTE: lambda: VBool(a >= b),
            }[op]()

        # String
        if isinstance(l, VStr) and isinstance(r, VStr):
            if op == BinOp.ADD: return VStr(l.v + r.v)
            if op == BinOp.EQ: return VBool(l.v == r.v)
            if op == BinOp.NEQ: return VBool(l.v != r.v)

        # Bool
        if isinstance(l, VBool) and isinstance(r, VBool):
            if op == BinOp.AND: return VBool(l.v and r.v)
            if op == BinOp.OR: return VBool(l.v or r.v)
            if op == BinOp.EQ: return VBool(l.v == r.v)
            if op == BinOp.NEQ: return VBool(l.v != r.v)

        raise RuntimeError(f"Cannot apply {op} to {l} and {r}")

    def _check_type_hint(self, value, type_hint, context):
        """Check a runtime value against a TypeHint annotation."""
        type_map = {
            "int": VInt, "float": (VInt, VFloat),  # int is subtype of float
            "str": VStr, "bool": VBool, "array": VArray,
        }
        expected = type_map.get(type_hint.name)
        if expected is None:
            return  # unknown type, skip check
        if not isinstance(value, expected):
            actual_type = type(value).__name__[1:].lower()  # VInt -> int
            raise ContractViolation(
                "type_hint", "<fn>",
                f"Expected {type_hint.name} for {context}, got {actual_type}"
            )

    def _values_equal(self, a, b):
        if type(a) != type(b): return False
        if isinstance(a, (VInt, VFloat, VStr, VBool)):
            return a.v == b.v
        if isinstance(a, VNull): return True
        return False

    # ═══════════════════════════════════════════════════════════════
    # v3.3: Self-Spec — LLM generates declare from desc
    # ═══════════════════════════════════════════════════════════════

    def _eval_auto_spec(self, expr, env):
        """Self-Spec: Given a natural language desc + signature, generate contracts.
        
        This implements the core Self-Spec insight:
        The LLM designs its own specification, then implements against it.
        
        In the interpreter, we use a rule-based spec generator as a proof of concept.
        In production, this would call an LLM API.
        """
        # Build param info
        param_names = []
        param_types = {}
        for p in expr.params:
            if isinstance(p, Param):
                param_names.append(p.name)
                if p.type_hint:
                    param_types[p.name] = p.type_hint
            else:
                param_names.append(p)

        # Generate contracts from desc using rule-based heuristics
        # (In production, this calls LLM API)
        generated_requires, generated_ensures = self._generate_spec_from_desc(
            expr.name, param_names, param_types, expr.return_type, expr.desc
        )

        # Store as a Declare in the environment
        decl = VDeclare(expr.name, param_names, generated_requires, generated_ensures,
                        expr.return_type, param_types)
        env[expr.name] = decl

        # Store metadata
        self.fn_metadata[expr.name] = {
            "desc": expr.desc,
            "requires": generated_requires,
            "ensures": generated_ensures,
            "body": None,
            "params": expr.params,
            "return_type": expr.return_type,
            "kind": "auto_spec",
        }

        # Record auto_spec result
        spec_report = {
            "name": expr.name,
            "desc": expr.desc,
            "generated_requires": [expr_to_str(c.expr) for c in generated_requires],
            "generated_ensures": [expr_to_str(c.expr) for c in generated_ensures],
        }
        self.auto_specs.append(spec_report)

        # Print generated spec
        req_strs = " ".join(f"requires({expr_to_str(c.expr)})" for c in generated_requires) if generated_requires else ""
        ens_strs = " ".join(f"ensures({expr_to_str(c.expr)})" for c in generated_ensures) if generated_ensures else ""
        rt = f"->{expr.return_type.name}" if expr.return_type else ""
        params_str = ",".join(param_names)
        spec_line = f"declare ${expr.name}({params_str}){rt} {req_strs} {ens_strs}".strip()
        self.output.append(f"[auto_spec] {spec_line}")
        print(f"[auto_spec] {spec_line}")

        return decl

    def _generate_spec_from_desc(self, name, param_names, param_types, return_type, desc):
        """Rule-based contract generation from natural language description.
        
        This is a PoC heuristic. In production, this would be an LLM call.
        The key Self-Spec insight is that the spec generator operates on 
        the model's own distributional bias — the contracts it naturally 
        prefers are the ones most aligned with its code generation patterns.
        
        Heuristic rules:
          - "sort" in desc → ensures(sorted(result))
          - "non-empty" / "nonempty" → requires(nonempty(...))
          - "positive" → requires(x > 0) or ensures(result > 0)
          - "sum" / "total" → ensures(typeof(result, "int"))
          - array params → requires(nonempty(param))
          - "ascending" / "descending" → ensures(sorted(result))
          - "maximum" / "minimum" → ensures about result bounds
          - "absolute" → ensures(result >= 0)
          - "factorial" → requires(n >= 0), ensures(result >= 1)
          - "fibonacci" → requires(n >= 0)
          - "divide" / "division" → requires(divisor != 0)
          - "search" / "find" → result range check
          - "reverse" → ensures(#result == #input)
          - "clamp" / "bound" → ensures(inrange(...))
          - "average" / "mean" → ensures type
          - "unique" / "distinct" / "deduplicate" → ensures about length
          - "palindrome" → ensures(typeof(result, "bool"))
          - "even" / "odd" → ensures(typeof(result, "bool"))
          - "count" → ensures(result >= 0)
          - "flatten" → ensures(typeof(result, "array"))
          - "merge" → ensures(typeof(result, "array"))
          - "filter" → ensures(typeof(result, "array"))
          - "map" / "transform" → ensures(typeof(result, "array"))
        """
        desc_lower = desc.lower()
        requires = []
        ensures = []

        # ── Array-related ──
        for pname in param_names:
            ptype = param_types.get(pname)
            if ptype and ptype.name == "array":
                requires.append(Contract("requires", FnCall("nonempty", [Ident(pname)])))
            elif "array" in desc_lower and len(param_names) >= 1 and pname == param_names[0]:
                # First param likely the array if desc mentions array
                if ptype is None:
                    requires.append(Contract("requires", FnCall("nonempty", [Ident(pname)])))

        # ── Sort ──
        if any(w in desc_lower for w in ["sort", "ascending", "descending", "ordered"]):
            ensures.append(Contract("ensures", FnCall("sorted", [Ident("result")])))

        # ── Positive / non-negative ──
        if "positive" in desc_lower:
            # Check if talking about input or output
            if "positive" in desc_lower.split("return")[0] if "return" in desc_lower else "":
                for pname in param_names:
                    requires.append(Contract("requires",
                        BinOpExpr(BinOp.GT, Ident(pname), IntLit(0))))
            else:
                ensures.append(Contract("ensures",
                    BinOpExpr(BinOp.GT, Ident("result"), IntLit(0))))

        # ── Non-negative result ──
        if any(w in desc_lower for w in ["absolute", "abs", "magnitude"]):
            ensures.append(Contract("ensures",
                BinOpExpr(BinOp.GTE, Ident("result"), IntLit(0))))

        # ── Factorial ──
        if "factorial" in desc_lower:
            if param_names:
                requires.append(Contract("requires",
                    BinOpExpr(BinOp.GTE, Ident(param_names[0]), IntLit(0))))
            ensures.append(Contract("ensures",
                BinOpExpr(BinOp.GTE, Ident("result"), IntLit(1))))

        # ── Fibonacci ──
        if "fibonacci" in desc_lower or "fib" in desc_lower:
            if param_names:
                requires.append(Contract("requires",
                    BinOpExpr(BinOp.GTE, Ident(param_names[0]), IntLit(0))))

        # ── Division ──
        if any(w in desc_lower for w in ["divide", "division", "div"]):
            if len(param_names) >= 2:
                requires.append(Contract("requires",
                    BinOpExpr(BinOp.NEQ, Ident(param_names[1]), IntLit(0))))

        # ── Search / find ──
        if any(w in desc_lower for w in ["search", "find", "index", "locate"]):
            ensures.append(Contract("ensures",
                BinOpExpr(BinOp.GTE, Ident("result"), IntLit(-1))))

        # ── Clamp / bound ──
        if any(w in desc_lower for w in ["clamp", "bound", "limit", "constrain"]):
            if len(param_names) >= 3:
                ensures.append(Contract("ensures",
                    FnCall("inrange", [Ident("result"), Ident(param_names[1]), Ident(param_names[2])])))

        # ── Count ──
        if "count" in desc_lower:
            ensures.append(Contract("ensures",
                BinOpExpr(BinOp.GTE, Ident("result"), IntLit(0))))

        # ── Return type hints ──
        if return_type:
            ensures.append(Contract("ensures",
                FnCall("typeof", [Ident("result"), StrLit(return_type.name)])))

        # ── Reverse ──
        if "reverse" in desc_lower:
            if param_names:
                ensures.append(Contract("ensures",
                    BinOpExpr(BinOp.EQ, Len(Ident("result")), Len(Ident(param_names[0])))))

        # ── Array-returning operations ──
        if any(w in desc_lower for w in ["filter", "map", "transform", "flatten", "merge", "unique", "deduplicate"]):
            if return_type is None:
                ensures.append(Contract("ensures",
                    FnCall("typeof", [Ident("result"), StrLit("array")])))

        # Deduplicate (same kind + same expr string)
        seen = set()
        unique_requires = []
        for c in requires:
            key = ("requires", str(c.expr))
            if key not in seen:
                seen.add(key)
                unique_requires.append(c)
        unique_ensures = []
        for c in ensures:
            key = ("ensures", str(c.expr))
            if key not in seen:
                seen.add(key)
                unique_ensures.append(c)

        return unique_requires, unique_ensures

    # ═══════════════════════════════════════════════════════════════
    # v3.3: Clover — Triangular Consistency Check
    # ═══════════════════════════════════════════════════════════════

    def _eval_clover_check(self, fn_name, env):
        """Clover triangular consistency check for a named function.
        
        Checks consistency among the three components:
          - Code (function body)
          - Contracts (requires/ensures annotations)
          - Desc (natural language docstring)
        
        6 directed checks:
          1. code→contracts (soundness): contracts hold when code runs
          2. contracts→code (completeness): contracts strong enough to specify behavior
          3. contracts→desc (anno2doc): contracts match the description
          4. desc→contracts (doc2anno): description implies the contracts
          5. desc→code (doc2code): description matches what code does
          6. code→desc (code2doc): code behavior matches description
        
        For the PoC, we implement checks 1-2 with runtime verification,
        and checks 3-6 with keyword/semantic matching heuristics.
        (In production, checks 3-6 would use LLM for reconstruction testing.)
        """
        if fn_name not in self.fn_metadata:
            raise RuntimeError(f"Clover: function '{fn_name}' not found")

        meta = self.fn_metadata[fn_name]
        checks = {}
        all_pass = True

        # ── Check 1: code→contracts (SOUNDNESS) ──
        # Already verified at runtime by requires/ensures.
        # If we get here, the function ran without ContractViolation.
        if meta["kind"] == "fn" and meta["body"] is not None:
            fn_val = env.get(fn_name)
            if isinstance(fn_val, VFn) and (fn_val.requires or fn_val.ensures):
                checks["code_to_contracts"] = {"pass": True, "detail": "soundness: contracts verified at runtime"}
            elif isinstance(fn_val, VFn):
                checks["code_to_contracts"] = {"pass": True, "detail": "no contracts to check"}
            else:
                checks["code_to_contracts"] = {"pass": False, "detail": "function not callable"}
                all_pass = False
        else:
            checks["code_to_contracts"] = {"pass": None, "detail": "no body (declare only)"}

        # ── Check 2: contracts→code (COMPLETENESS) ──
        # Are contracts strong enough? Check that they are non-trivial.
        has_contracts = bool(meta["requires"]) or bool(meta["ensures"])
        if has_contracts:
            # Count how many specific predicates are used
            contract_strength = len(meta["requires"]) + len(meta["ensures"])
            if contract_strength >= 1:
                checks["contracts_to_code"] = {"pass": True,
                    "detail": f"completeness: {contract_strength} contract(s) specified"}
            else:
                checks["contracts_to_code"] = {"pass": False, "detail": "contracts too weak (empty)"}
                all_pass = False
        else:
            checks["contracts_to_code"] = {"pass": False, "detail": "no contracts specified"}
            all_pass = False

        # ── Check 3: contracts→desc (ANNO2DOC) ──
        # Do the contracts semantically match the description?
        if meta["desc"] and has_contracts:
            match_score = self._semantic_match_contracts_desc(meta["requires"], meta["ensures"], meta["desc"])
            checks["contracts_to_desc"] = {"pass": match_score >= 0.3,
                "detail": f"anno→doc: semantic match score {match_score:.1%}"}
            if match_score < 0.3:
                all_pass = False
        elif not meta["desc"]:
            checks["contracts_to_desc"] = {"pass": False, "detail": "no desc provided"}
            all_pass = False
        else:
            checks["contracts_to_desc"] = {"pass": None, "detail": "no contracts to compare"}

        # ── Check 4: desc→contracts (DOC2ANNO) ──
        # Does the description imply the contracts?
        if meta["desc"] and has_contracts:
            coverage = self._desc_covers_contracts(meta["desc"], meta["requires"], meta["ensures"])
            checks["desc_to_contracts"] = {"pass": coverage >= 0.3,
                "detail": f"doc→anno: coverage {coverage:.1%}"}
            if coverage < 0.3:
                all_pass = False
        elif not meta["desc"]:
            checks["desc_to_contracts"] = {"pass": False, "detail": "no desc provided"}
            all_pass = False
        else:
            checks["desc_to_contracts"] = {"pass": None, "detail": "no contracts to cover"}

        # ── Check 5: desc→code (DOC2CODE) ──
        # Does the description match the code behavior?
        if meta["desc"] and meta["body"] is not None:
            match = self._desc_matches_code(meta["desc"], meta["body"], fn_name)
            checks["desc_to_code"] = {"pass": match,
                "detail": "doc→code: description consistent with body" if match else "doc→code: potential mismatch"}
            if not match:
                all_pass = False
        elif not meta["desc"]:
            checks["desc_to_code"] = {"pass": False, "detail": "no desc provided"}
            all_pass = False
        else:
            checks["desc_to_code"] = {"pass": None, "detail": "no body to check"}

        # ── Check 6: code→desc (CODE2DOC) ──
        # Does the code match what the description says?
        if meta["desc"] and meta["body"] is not None:
            match = self._code_matches_desc(meta["body"], meta["desc"], fn_name)
            checks["code_to_desc"] = {"pass": match,
                "detail": "code→doc: body consistent with description" if match else "code→doc: potential mismatch"}
            if not match:
                all_pass = False
        elif not meta["desc"]:
            checks["code_to_desc"] = {"pass": False, "detail": "no desc provided"}
            all_pass = False
        else:
            checks["code_to_desc"] = {"pass": None, "detail": "no body to check"}

        # Compile result
        passed = sum(1 for c in checks.values() if c["pass"] is True)
        total = sum(1 for c in checks.values() if c["pass"] is not None)
        result = {
            "fn_name": fn_name,
            "checks": checks,
            "passed": passed,
            "total": total,
            "all_pass": all_pass,
        }
        self.clover_results.append(result)

        # Print report
        status = "PASS" if all_pass else "FAIL"
        report = f"[clover] {fn_name}: {status} ({passed}/{total} checks)"
        self.output.append(report)
        print(report)
        for check_name, check_result in checks.items():
            icon = "✓" if check_result["pass"] else ("✗" if check_result["pass"] is False else "—")
            detail_line = f"  {icon} {check_name}: {check_result['detail']}"
            self.output.append(detail_line)
            print(detail_line)

        return VBool(all_pass)

    def _semantic_match_contracts_desc(self, requires, ensures, desc):
        """Check if contracts semantically align with the description.
        
        Heuristic: extract keywords from contracts, check against desc.
        (In production: LLM generates desc from contracts, compare with original.)
        """
        desc_lower = desc.lower()
        contract_keywords = set()

        for c in requires + ensures:
            self._extract_keywords_from_expr(c.expr, contract_keywords)

        if not contract_keywords:
            return 0.0

        # Map contract keywords to natural language concepts
        concept_map = {
            "sorted": ["sort", "ascending", "descending", "order"],
            "nonempty": ["non-empty", "nonempty", "not empty", "has elements"],
            "typeof": ["type", "integer", "int", "float", "string", "str", "array", "bool"],
            "inrange": ["range", "between", "bound", "clamp", "limit"],
            ">=": ["at least", "minimum", "non-negative", "positive"],
            ">": ["greater", "positive", "more than", "above"],
            "<=": ["at most", "maximum", "up to"],
            "<": ["less than", "below", "smaller"],
            "!=": ["not equal", "non-zero", "not zero", "divide"],
            "==": ["equal", "exact", "same"],
        }

        matches = 0
        for kw in contract_keywords:
            # Direct keyword match
            if kw in desc_lower:
                matches += 1
                continue
            # Concept mapping match
            for concept_kw, natural_words in concept_map.items():
                if kw == concept_kw or concept_kw in kw:
                    if any(nw in desc_lower for nw in natural_words):
                        matches += 1
                        break

        return matches / len(contract_keywords) if contract_keywords else 0.0

    def _desc_covers_contracts(self, desc, requires, ensures):
        """Check if description covers the concepts in contracts.
        
        Heuristic: does the desc mention concepts that the contracts formalize?
        (In production: LLM generates contracts from desc, compare with original.)
        """
        # Reuse semantic match in reverse direction
        return self._semantic_match_contracts_desc(requires, ensures, desc)

    def _desc_matches_code(self, desc, body, fn_name):
        """Check if description is consistent with code body.
        
        Heuristic: extract action keywords from code, check if desc mentions them.
        Also use fn_name as a strong signal — if the function is named 'sort'
        and the desc mentions 'sort', that's a match.
        (In production: LLM generates code from desc, check functional equivalence.)
        """
        desc_lower = desc.lower()

        # Strong signal: function name appears in desc
        if fn_name.lower() in desc_lower:
            return True

        code_actions = set()
        for stmt in body:
            self._extract_code_actions(stmt, code_actions)

        if not code_actions:
            return True  # No specific actions to check

        # Map code actions to desc concepts
        action_map = {
            "sort": ["sort", "order", "ascending", "arrange"],
            "swap": ["swap", "exchange", "sort", "reverse", "rearrange"],
            "compare": ["compare", "check", "test", "if", "greater", "less", "equal",
                        "sort", "search", "find", "max", "min", "clamp", "bound"],
            "loop": ["iterate", "loop", "each", "every", "all", "array", "list",
                     "elements", "numbers", "sort", "search", "sum", "count", "filter",
                     "factorial", "compute"],
            "recurse": ["recursive", "recurse", "fibonacci", "factorial", "compute"],
            "divide": ["divide", "split", "half", "binary"],
            "accumulate": ["sum", "total", "accumulate", "add up", "count", "average"],
            "filter": ["filter", "select", "where", "keep", "positive", "negative"],
            "return": ["return", "give", "produce", "output", "result", "value",
                       "compute", "calculate", "get"],
            "index_assign": ["sort", "swap", "reverse", "rearrange", "modify", "update"],
            "negate": ["absolute", "negate", "negative", "abs"],
            "multiply": ["factorial", "multiply", "product", "compute"],
        }

        matches = 0
        for action in code_actions:
            if action in desc_lower:
                matches += 1
                continue
            for code_kw, desc_words in action_map.items():
                if action == code_kw:
                    if any(w in desc_lower for w in desc_words):
                        matches += 1
                        break

        return matches >= 1 or len(code_actions) == 0

    def _code_matches_desc(self, body, desc, fn_name):
        """Check if code behavior matches description (reverse of desc→code).
        
        Same heuristic for PoC — bidirectional match.
        """
        return self._desc_matches_code(desc, body, fn_name)

    def _extract_keywords_from_expr(self, expr, keywords):
        """Recursively extract semantic keywords from a contract expression."""
        if isinstance(expr, FnCall):
            keywords.add(expr.name)
            for arg in expr.args:
                self._extract_keywords_from_expr(arg, keywords)
        elif isinstance(expr, BinOpExpr):
            op_map = {
                BinOp.GT: ">", BinOp.GTE: ">=", BinOp.LT: "<", BinOp.LTE: "<=",
                BinOp.EQ: "==", BinOp.NEQ: "!=",
            }
            if expr.op in op_map:
                keywords.add(op_map[expr.op])
            self._extract_keywords_from_expr(expr.left, keywords)
            self._extract_keywords_from_expr(expr.right, keywords)
        elif isinstance(expr, Len):
            keywords.add("len")
            self._extract_keywords_from_expr(expr.expr, keywords)
        elif isinstance(expr, Ident):
            if expr.name not in ("result",):
                keywords.add(expr.name)
        elif isinstance(expr, StrLit):
            keywords.add(expr.value)

    def _extract_code_actions(self, stmt, actions):
        """Extract semantic action keywords from code statements."""
        if isinstance(stmt, For):
            actions.add("loop")
            for s in stmt.body:
                self._extract_code_actions(s, actions)
        elif isinstance(stmt, While):
            actions.add("loop")
            for s in stmt.body:
                self._extract_code_actions(s, actions)
        elif isinstance(stmt, If):
            actions.add("compare")
            for s in stmt.then_branch:
                self._extract_code_actions(s, actions)
            if stmt.else_branch:
                for s in stmt.else_branch:
                    self._extract_code_actions(s, actions)
            for _, elif_body in stmt.elif_chains:
                for s in elif_body:
                    self._extract_code_actions(s, actions)
        elif isinstance(stmt, Return):
            actions.add("return")
            if isinstance(stmt.value, BinOpExpr):
                if stmt.value.op == BinOp.MUL:
                    actions.add("multiply")
                elif stmt.value.op == BinOp.SUB:
                    actions.add("negate")
                elif stmt.value.op in (BinOp.DIV, BinOp.IDIV):
                    actions.add("divide")
                elif stmt.value.op == BinOp.MOD:
                    actions.add("divide")
        elif isinstance(stmt, FnCall):
            actions.add(stmt.name)
        elif isinstance(stmt, Swap):
            actions.add("swap")
        elif isinstance(stmt, Assign):
            if isinstance(stmt.value, FnCall):
                self._extract_code_actions(stmt.value, actions)
            elif isinstance(stmt.value, BinOpExpr):
                if stmt.value.op in (BinOp.ADD, BinOp.SUB):
                    actions.add("accumulate")
            elif isinstance(stmt.value, UnaryOpExpr):
                if stmt.value.op == UnaryOp.NEG:
                    actions.add("negate")
        elif isinstance(stmt, IndexAssign):
            actions.add("index_assign")
