"""AISCRIPT v3 AST — extended from v1 with contract nodes."""

from dataclasses import dataclass, field
from typing import Union
from enum import Enum, auto


class BinOp(Enum):
    ADD = auto(); SUB = auto(); MUL = auto(); DIV = auto(); IDIV = auto()
    MOD = auto(); POW = auto()
    EQ = auto(); NEQ = auto(); LT = auto(); GT = auto(); LTE = auto(); GTE = auto()
    AND = auto(); OR = auto()


class UnaryOp(Enum):
    NEG = auto(); NOT = auto()


# ── Contract types ──
@dataclass
class Contract:
    """A requires/ensures clause attached to a function."""
    kind: str  # "requires" or "ensures"
    expr: 'Expr'  # The condition expression


@dataclass
class TypeHint:
    """Optional type annotation: int, float, str, bool, array, or None."""
    name: str  # "int", "float", "str", "bool", "array"


@dataclass
class Param:
    """Function parameter with optional type hint."""
    name: str
    type_hint: TypeHint = None


# ── Expression nodes ──
@dataclass
class Expr:
    pass

@dataclass
class IntLit(Expr):
    value: int

@dataclass
class FloatLit(Expr):
    value: float

@dataclass
class StrLit(Expr):
    value: str

@dataclass
class BoolLit(Expr):
    value: bool

@dataclass
class NullLit(Expr):
    pass

@dataclass
class Ident(Expr):
    name: str

@dataclass
class ArrayLit(Expr):
    elems: list

@dataclass
class BinOpExpr(Expr):
    op: BinOp
    left: Expr
    right: Expr

@dataclass
class UnaryOpExpr(Expr):
    op: UnaryOp
    expr: Expr

@dataclass
class Assign(Expr):
    name: str
    value: Expr

@dataclass
class FnDef(Expr):
    """Function definition with optional contracts, type hints, and docstring.
    
    AISCRIPT v3.3 syntax:
      $add(a:int, b:int)->int
        desc("Add two integers, returns their sum")
        requires(a >= 0) ensures(result > 0) { ^a + b }
    """
    name: str
    params: list  # list of Param (or str for backward compat)
    body: list
    requires: list = field(default_factory=list)  # list of Contract
    ensures: list = field(default_factory=list)    # list of Contract
    return_type: TypeHint = None  # optional return type hint
    desc: str = None  # natural language description (Clover docstring)

@dataclass
class Declare(Expr):
    """Declaration without body — spec-only for LLM code generation.
    
    declare $sort(a:array)->array
      desc("Sort an array of numbers in ascending order")
      requires(nonempty(a)) ensures(sorted(result))
    """
    name: str
    params: list  # list of Param
    requires: list = field(default_factory=list)
    ensures: list = field(default_factory=list)
    return_type: TypeHint = None
    desc: str = None  # natural language description

@dataclass
class AutoSpec(Expr):
    """Self-Spec: generate declare from natural language description.
    
    auto_spec $sort(a:array)->array desc("Sort array ascending")
    
    The evaluator/toolchain uses LLM to generate requires/ensures from desc.
    """
    name: str
    params: list  # list of Param
    return_type: TypeHint = None
    desc: str = ""  # the natural language description

@dataclass
class CloverCheck(Expr):
    """Clover triangular consistency check.
    
    clover(fn_name)
    
    Checks consistency among code, desc (docstring), and contracts (annotations)
    for the named function. Implements 6 directed checks:
      1. code → contracts (soundness): runtime verification
      2. contracts → code (completeness): can contracts reconstruct code?
      3. contracts → desc: does desc match contracts?
      4. desc → contracts: can desc reconstruct contracts?
      5. desc → code: can desc reconstruct code?
      6. code → desc: does code match desc?
    """
    fn_name: str

@dataclass
class Pipe(Expr):
    """Pipe operator: expr |> fn → fn(expr)"""
    value: Expr
    func: Expr

@dataclass
class FnCall(Expr):
    name: str
    args: list

@dataclass
class Lambda(Expr):
    params: list
    body: Expr

@dataclass
class If(Expr):
    condition: Expr
    then_branch: list
    else_branch: list = None
    elif_chains: list = field(default_factory=list)

@dataclass
class While(Expr):
    condition: Expr
    body: list

@dataclass
class For(Expr):
    var: str
    iterable: Expr
    body: list

@dataclass
class Range(Expr):
    start: Expr
    end: Expr

@dataclass
class Return(Expr):
    value: Expr

@dataclass
class Print(Expr):
    value: Expr

@dataclass
class Map(Expr):
    array: Expr
    func: Expr

@dataclass
class Filter(Expr):
    array: Expr
    func: Expr

@dataclass
class Reduce(Expr):
    array: Expr
    func: Expr
    init: Expr

@dataclass
class Len(Expr):
    expr: Expr

@dataclass
class Concat(Expr):
    left: Expr
    right: Expr

@dataclass
class Index(Expr):
    array: Expr
    index: Expr

@dataclass
class IndexAssign(Expr):
    array: Expr
    index: Expr
    value: Expr

@dataclass
class Slice(Expr):
    array: Expr
    start: Expr = None
    end: Expr = None

@dataclass
class Match(Expr):
    expr: Expr
    arms: list  # list of (pattern, result)

@dataclass
class Block(Expr):
    stmts: list


# ── v3.2 Semantic Shorthand nodes ──

@dataclass
class Swap(Expr):
    """Swap two variables: a <=> b"""
    left: str   # variable name
    right: str  # variable name

@dataclass
class Push(Expr):
    """Array push: arr <+ elem  (equivalent to arr = arr ++ [elem])"""
    array: Expr
    value: Expr

@dataclass
class Accumulate(Expr):
    """Sum/accumulate: arr +=> init  (equivalent to arr <+> (\\(a,b)->a+b, init))"""
    array: Expr
    init: Expr

@dataclass
class Guard(Expr):
    """Guard clause in function: guard(cond, fallback)
    If cond is false, immediately return fallback."""
    condition: Expr
    fallback: Expr

@dataclass
class CondAssign(Expr):
    """Conditional assignment: x ?= expr, default
    Assign expr to x if truthy, else assign default."""
    name: str
    expr: Expr
    default: Expr

@dataclass
class InterpolatedStr(Expr):
    """String interpolation: `hello {name}, age {age}`
    Parts is a list of (str_literal | Expr)."""
    parts: list  # list of StrLit and Expr nodes


# ── Pretty printer for AST expressions ──

def expr_to_str(expr) -> str:
    """Convert an AST expression node to readable AISCRIPT source string."""
    if isinstance(expr, IntLit):
        return str(expr.value)
    if isinstance(expr, FloatLit):
        return str(expr.value)
    if isinstance(expr, StrLit):
        return f'"{expr.value}"'
    if isinstance(expr, BoolLit):
        return "true" if expr.value else "false"
    if isinstance(expr, NullLit):
        return "_"
    if isinstance(expr, Ident):
        return expr.name
    if isinstance(expr, BinOpExpr):
        op_map = {
            BinOp.ADD: "+", BinOp.SUB: "-", BinOp.MUL: "*", BinOp.DIV: "/",
            BinOp.IDIV: "//", BinOp.MOD: "%", BinOp.POW: "**",
            BinOp.EQ: "==", BinOp.NEQ: "!=", BinOp.LT: "<", BinOp.GT: ">",
            BinOp.LTE: "<=", BinOp.GTE: ">=", BinOp.AND: "&", BinOp.OR: "|",
        }
        op_str = op_map.get(expr.op, "?")
        return f"{expr_to_str(expr.left)}{op_str}{expr_to_str(expr.right)}"
    if isinstance(expr, UnaryOpExpr):
        if expr.op == UnaryOp.NEG:
            return f"-{expr_to_str(expr.expr)}"
        if expr.op == UnaryOp.NOT:
            return f"!{expr_to_str(expr.expr)}"
    if isinstance(expr, FnCall):
        args = ",".join(expr_to_str(a) for a in expr.args)
        return f"{expr.name}({args})"
    if isinstance(expr, Len):
        return f"#{expr_to_str(expr.expr)}"
    if isinstance(expr, ArrayLit):
        elems = ",".join(expr_to_str(e) for e in expr.elems)
        return f"[{elems}]"
    if isinstance(expr, Index):
        return f"{expr_to_str(expr.array)}[{expr_to_str(expr.index)}]"
    if isinstance(expr, Lambda):
        params = ",".join(expr.params)
        return f"\\({params})->{expr_to_str(expr.body)}"
    if isinstance(expr, Range):
        return f"{expr_to_str(expr.start)}..{expr_to_str(expr.end)}"
    if isinstance(expr, Concat):
        return f"{expr_to_str(expr.left)}++{expr_to_str(expr.right)}"
    if isinstance(expr, Pipe):
        return f"{expr_to_str(expr.value)}|>{expr_to_str(expr.func)}"
    # Fallback: use repr
    return repr(expr)
