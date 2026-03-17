"""AISCRIPT v3.3 — Token Budget Reallocation Language + Self-Spec + Clover."""
from .lexer import Lexer
from .parser import Parser
from .eval import Evaluator, ContractViolation

def run(source: str, quiet=False) -> Evaluator:
    """Run AISCRIPT source code, return evaluator with results."""
    lex = Lexer(source)
    tokens = lex.tokenize()
    parser = Parser(tokens)
    program = parser.parse_program()
    evaluator = Evaluator()
    evaluator.eval_program(program)
    return evaluator
