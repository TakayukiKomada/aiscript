"""AISCRIPT v3 Lexer — based on v1 Rust lexer with contract extensions."""

from enum import Enum, auto
from dataclasses import dataclass
from typing import Union


class TokenType(Enum):
    # Literals
    INT = auto()
    FLOAT = auto()
    STR = auto()
    BOOL = auto()
    NULL = auto()
    IDENT = auto()

    # Keywords (1 char each, from v1)
    DOLLAR = auto()      # $ = function def
    QUESTION = auto()    # ? = if
    COLON = auto()       # : = else
    TILDE = auto()       # ~ = while
    AT = auto()          # @ = for
    CARET = auto()       # ^ = return
    BANG = auto()         # ! = print
    BACKSLASH = auto()   # \ = lambda
    AMPERSAND = auto()   # & = and
    PIPE = auto()        # | = or
    UNDERSCORE = auto()  # _ = wildcard/null

    # Arithmetic
    PLUS = auto()
    MINUS = auto()
    STAR = auto()
    SLASH = auto()
    PERCENT = auto()
    DOUBLE_STAR = auto()  # **
    DOUBLE_SLASH = auto() # //

    # Comparison
    EQ = auto()           # =
    EQEQ = auto()         # ==
    BANGEQ = auto()       # !=
    LT = auto()
    GT = auto()
    LTEQ = auto()
    GTEQ = auto()

    # Array ops
    DBL_GT = auto()       # >> = map
    DBL_LT = auto()       # << = filter
    REDUCE = auto()       # <+> = reduce
    DOT_DOT = auto()      # .. = range
    HASH = auto()          # # = len
    PLUS_PLUS = auto()    # ++ = concat
    DBL_QUESTION = auto() # ?? = pattern match

    # Delimiters
    LPAREN = auto()
    RPAREN = auto()
    LBRACE = auto()
    RBRACE = auto()
    LBRACKET = auto()
    RBRACKET = auto()
    COMMA = auto()
    ARROW = auto()        # ->
    NEWLINE = auto()
    EOF = auto()

    # v3.1 extensions
    PIPE_GT = auto()      # |> = pipe operator

    # v3.2 semantic shorthand extensions
    SWAP = auto()         # <=> = swap
    PUSH = auto()         # <+ = array push
    ACCUM = auto()        # +=> = accumulate/sum
    GUARD = auto()        # guard keyword
    QUESTION_EQ = auto()  # ?= = conditional assign
    BACKTICK = auto()     # ` = string interpolation start/end

    # === v3 CONTRACT EXTENSIONS ===
    REQUIRES = auto()     # requires keyword
    ENSURES = auto()      # ensures keyword
    SORTED = auto()       # sorted builtin check
    NONEMPTY = auto()     # nonempty builtin check
    TYPEOF = auto()       # typeof builtin check
    INRANGE = auto()      # inrange builtin check
    DECLARE = auto()      # declare keyword (spec-only, no body)

    # === v3.3 SELF-SPEC + CLOVER EXTENSIONS ===
    DESC = auto()         # desc keyword (natural language docstring)
    AUTO_SPEC = auto()    # auto_spec keyword (LLM generates declare from desc)
    CLOVER = auto()       # clover keyword (triangular consistency check)


@dataclass
class Token:
    type: TokenType
    value: Union[int, float, str, bool, None] = None
    pos: int = 0

    def __repr__(self):
        if self.value is not None:
            return f"Token({self.type.name}, {self.value!r})"
        return f"Token({self.type.name})"


# Contract keywords
CONTRACT_KEYWORDS = {
    "requires": TokenType.REQUIRES,
    "ensures": TokenType.ENSURES,
    "sorted": TokenType.SORTED,
    "nonempty": TokenType.NONEMPTY,
    "typeof": TokenType.TYPEOF,
    "inrange": TokenType.INRANGE,
    "declare": TokenType.DECLARE,
    "guard": TokenType.GUARD,
    "desc": TokenType.DESC,
    "auto_spec": TokenType.AUTO_SPEC,
    "clover": TokenType.CLOVER,
}


class Lexer:
    def __init__(self, source: str):
        self.source = source
        self.pos = 0
        self.tokens: list[Token] = []

    def peek(self) -> str | None:
        if self.pos < len(self.source):
            return self.source[self.pos]
        return None

    def peek_next(self) -> str | None:
        if self.pos + 1 < len(self.source):
            return self.source[self.pos + 1]
        return None

    def advance(self) -> str | None:
        if self.pos < len(self.source):
            ch = self.source[self.pos]
            self.pos += 1
            return ch
        return None

    def add(self, ttype: TokenType, value=None):
        self.tokens.append(Token(ttype, value, self.pos))

    def tokenize(self) -> list[Token]:
        while (ch := self.peek()) is not None:
            if ch in (' ', '\t', '\r'):
                self.advance()
            elif ch == '\n':
                self.advance()
                if self.tokens and self.tokens[-1].type != TokenType.NEWLINE:
                    self.add(TokenType.NEWLINE)
            elif ch == '"':
                self._read_string()
            elif ch.isdigit():
                self._read_number()
            elif ch.isalpha() or ch == '_':
                self._read_ident()
            elif ch == '$':
                self.advance(); self.add(TokenType.DOLLAR)
            elif ch == '?':
                self.advance()
                if self.peek() == '?':
                    self.advance(); self.add(TokenType.DBL_QUESTION)
                elif self.peek() == '=':
                    self.advance(); self.add(TokenType.QUESTION_EQ)
                else:
                    self.add(TokenType.QUESTION)
            elif ch == ':':
                self.advance(); self.add(TokenType.COLON)
            elif ch == '~':
                self.advance(); self.add(TokenType.TILDE)
            elif ch == '@':
                self.advance(); self.add(TokenType.AT)
            elif ch == '^':
                self.advance(); self.add(TokenType.CARET)
            elif ch == '!':
                self.advance()
                if self.peek() == '=':
                    self.advance(); self.add(TokenType.BANGEQ)
                else:
                    self.add(TokenType.BANG)
            elif ch == '\\':
                self.advance(); self.add(TokenType.BACKSLASH)
            elif ch == '&':
                self.advance(); self.add(TokenType.AMPERSAND)
            elif ch == '|':
                self.advance()
                if self.peek() == '>':
                    self.advance(); self.add(TokenType.PIPE_GT)
                else:
                    self.add(TokenType.PIPE)
            elif ch == '+':
                self.advance()
                if self.peek() == '+':
                    self.advance(); self.add(TokenType.PLUS_PLUS)
                elif self.peek() == '=' and self.peek_next() == '>':
                    self.advance(); self.advance(); self.add(TokenType.ACCUM)
                else:
                    self.add(TokenType.PLUS)
            elif ch == '-':
                self.advance()
                if self.peek() == '>':
                    self.advance(); self.add(TokenType.ARROW)
                else:
                    self.add(TokenType.MINUS)
            elif ch == '*':
                self.advance()
                if self.peek() == '*':
                    self.advance(); self.add(TokenType.DOUBLE_STAR)
                else:
                    self.add(TokenType.STAR)
            elif ch == '/':
                self.advance()
                if self.peek() == '/':
                    self.advance(); self.add(TokenType.DOUBLE_SLASH)
                else:
                    self.add(TokenType.SLASH)
            elif ch == '%':
                self.advance(); self.add(TokenType.PERCENT)
            elif ch == '=':
                self.advance()
                if self.peek() == '=':
                    self.advance(); self.add(TokenType.EQEQ)
                else:
                    self.add(TokenType.EQ)
            elif ch == '<':
                self.advance()
                nxt = self.peek()
                if nxt == '=':
                    self.advance()
                    if self.peek() == '>':
                        self.advance(); self.add(TokenType.SWAP)
                    else:
                        self.add(TokenType.LTEQ)
                elif nxt == '<':
                    self.advance(); self.add(TokenType.DBL_LT)
                elif nxt == '+':
                    self.advance()
                    if self.peek() == '>':
                        self.advance(); self.add(TokenType.REDUCE)
                    else:
                        self.add(TokenType.PUSH)
                else:
                    self.add(TokenType.LT)
            elif ch == '>':
                self.advance()
                nxt = self.peek()
                if nxt == '=':
                    self.advance(); self.add(TokenType.GTEQ)
                elif nxt == '>':
                    self.advance(); self.add(TokenType.DBL_GT)
                else:
                    self.add(TokenType.GT)
            elif ch == '#':
                self.advance(); self.add(TokenType.HASH)
            elif ch == '.':
                self.advance()
                if self.peek() == '.':
                    self.advance(); self.add(TokenType.DOT_DOT)
                else:
                    raise SyntaxError(f"Unexpected '.' at pos {self.pos}")
            elif ch == '(':
                self.advance(); self.add(TokenType.LPAREN)
            elif ch == ')':
                self.advance(); self.add(TokenType.RPAREN)
            elif ch == '{':
                self.advance(); self.add(TokenType.LBRACE)
            elif ch == '}':
                self.advance(); self.add(TokenType.RBRACE)
            elif ch == '[':
                self.advance(); self.add(TokenType.LBRACKET)
            elif ch == ']':
                self.advance(); self.add(TokenType.RBRACKET)
            elif ch == ',':
                self.advance(); self.add(TokenType.COMMA)
            elif ch == ';':
                # Comment: skip to EOL
                while self.peek() is not None and self.peek() != '\n':
                    self.advance()
            elif ch == '`':
                self._read_interpolated_string()
            else:
                raise SyntaxError(f"Unexpected char '{ch}' at pos {self.pos}")

        # Remove trailing newline
        if self.tokens and self.tokens[-1].type == TokenType.NEWLINE:
            self.tokens.pop()
        self.add(TokenType.EOF)
        return self.tokens

    def _read_string(self):
        self.advance()  # skip opening "
        s = []
        while True:
            ch = self.advance()
            if ch is None:
                raise SyntaxError("Unterminated string")
            if ch == '"':
                break
            if ch == '\\':
                nxt = self.advance()
                if nxt == 'n': s.append('\n')
                elif nxt == 't': s.append('\t')
                elif nxt == '\\': s.append('\\')
                elif nxt == '"': s.append('"')
                elif nxt is None: raise SyntaxError("Unterminated escape")
                else: s.append('\\'); s.append(nxt)
            else:
                s.append(ch)
        self.add(TokenType.STR, ''.join(s))

    def _read_number(self):
        num_str = []
        is_float = False
        while self.peek() is not None and (self.peek().isdigit() or self.peek() == '.'):
            ch = self.advance()
            if ch == '.':
                if self.peek() == '.':
                    # Range operator ..
                    n = int(''.join(num_str))
                    self.add(TokenType.INT, n)
                    self.advance()  # consume second dot
                    self.add(TokenType.DOT_DOT)
                    return
                is_float = True
            num_str.append(ch)
        val = ''.join(num_str)
        if is_float:
            self.add(TokenType.FLOAT, float(val))
        else:
            self.add(TokenType.INT, int(val))

    def _read_ident(self):
        name = []
        while self.peek() is not None and (self.peek().isalnum() or self.peek() == '_'):
            name.append(self.advance())
        word = ''.join(name)

        # Check keywords
        if word == 'true':
            self.add(TokenType.BOOL, True)
        elif word == 'false':
            self.add(TokenType.BOOL, False)
        elif word == '_':
            self.add(TokenType.UNDERSCORE)
        elif word in CONTRACT_KEYWORDS:
            self.add(CONTRACT_KEYWORDS[word])
        else:
            self.add(TokenType.IDENT, word)

    def _read_interpolated_string(self):
        """Read backtick-delimited string with {expr} interpolation.
        
        `hello {name}, you are {age} years old`
        
        Emits a sequence of tokens that the parser will assemble:
        BACKTICK, STR "hello ", LBRACE, IDENT name, RBRACE, STR ", you are ",
        LBRACE, IDENT age, RBRACE, STR " years old", BACKTICK
        """
        self.advance()  # consume opening `
        self.add(TokenType.BACKTICK)  # marker for parser
        buf = []
        while True:
            ch = self.peek()
            if ch is None:
                raise SyntaxError("Unterminated interpolated string")
            if ch == '`':
                # Flush any pending text
                if buf:
                    self.add(TokenType.STR, ''.join(buf))
                    buf = []
                self.advance()  # consume closing `
                self.add(TokenType.BACKTICK)
                return
            if ch == '{':
                # Flush text before interpolation
                if buf:
                    self.add(TokenType.STR, ''.join(buf))
                    buf = []
                self.advance()  # consume {
                self.add(TokenType.LBRACE)
                # Lex the expression inside { ... } 
                depth = 1
                while depth > 0:
                    ic = self.peek()
                    if ic is None:
                        raise SyntaxError("Unterminated interpolation in string")
                    if ic == '{':
                        depth += 1
                    elif ic == '}':
                        depth -= 1
                        if depth == 0:
                            self.advance()
                            self.add(TokenType.RBRACE)
                            break
                    # Lex one token at a time inside interpolation
                    if depth > 0:
                        if ic in (' ', '\t', '\r'):
                            self.advance()
                        elif ic.isdigit():
                            self._read_number()
                        elif ic.isalpha() or ic == '_':
                            self._read_ident()
                        elif ic == '"':
                            self._read_string()
                        elif ic == '+':
                            self.advance()
                            if self.peek() == '+':
                                self.advance(); self.add(TokenType.PLUS_PLUS)
                            elif self.peek() == '=' and self.peek_next() == '>':
                                self.advance(); self.advance(); self.add(TokenType.ACCUM)
                            else:
                                self.add(TokenType.PLUS)
                        elif ic == '-':
                            self.advance()
                            if self.peek() == '>':
                                self.advance(); self.add(TokenType.ARROW)
                            else:
                                self.add(TokenType.MINUS)
                        elif ic == '*':
                            self.advance()
                            if self.peek() == '*':
                                self.advance(); self.add(TokenType.DOUBLE_STAR)
                            else:
                                self.add(TokenType.STAR)
                        elif ic == '/':
                            self.advance()
                            if self.peek() == '/':
                                self.advance(); self.add(TokenType.DOUBLE_SLASH)
                            else:
                                self.add(TokenType.SLASH)
                        elif ic == '%':
                            self.advance(); self.add(TokenType.PERCENT)
                        elif ic == '=':
                            self.advance()
                            if self.peek() == '=':
                                self.advance(); self.add(TokenType.EQEQ)
                            else:
                                self.add(TokenType.EQ)
                        elif ic == '!':
                            self.advance()
                            if self.peek() == '=':
                                self.advance(); self.add(TokenType.BANGEQ)
                            else:
                                self.add(TokenType.BANG)
                        elif ic == '<':
                            self.advance()
                            nxt = self.peek()
                            if nxt == '=':
                                self.advance()
                                if self.peek() == '>':
                                    self.advance(); self.add(TokenType.SWAP)
                                else:
                                    self.add(TokenType.LTEQ)
                            elif nxt == '<':
                                self.advance(); self.add(TokenType.DBL_LT)
                            elif nxt == '+':
                                self.advance()
                                if self.peek() == '>':
                                    self.advance(); self.add(TokenType.REDUCE)
                                else:
                                    self.add(TokenType.PUSH)
                            else:
                                self.add(TokenType.LT)
                        elif ic == '>':
                            self.advance()
                            nxt = self.peek()
                            if nxt == '=':
                                self.advance(); self.add(TokenType.GTEQ)
                            elif nxt == '>':
                                self.advance(); self.add(TokenType.DBL_GT)
                            else:
                                self.add(TokenType.GT)
                        elif ic == '|':
                            self.advance()
                            if self.peek() == '>':
                                self.advance(); self.add(TokenType.PIPE_GT)
                            else:
                                self.add(TokenType.PIPE)
                        elif ic == '&':
                            self.advance(); self.add(TokenType.AMPERSAND)
                        elif ic == '\\':
                            self.advance(); self.add(TokenType.BACKSLASH)
                        elif ic == '(':
                            self.advance(); self.add(TokenType.LPAREN)
                        elif ic == ')':
                            self.advance(); self.add(TokenType.RPAREN)
                        elif ic == '[':
                            self.advance(); self.add(TokenType.LBRACKET)
                        elif ic == ']':
                            self.advance(); self.add(TokenType.RBRACKET)
                        elif ic == ',':
                            self.advance(); self.add(TokenType.COMMA)
                        elif ic == '#':
                            self.advance(); self.add(TokenType.HASH)
                        elif ic == '.':
                            self.advance()
                            if self.peek() == '.':
                                self.advance(); self.add(TokenType.DOT_DOT)
                        else:
                            self.advance()  # skip unknown chars in interpolation
            elif ch == '\\':
                self.advance()
                nxt = self.advance()
                if nxt == 'n': buf.append('\n')
                elif nxt == 't': buf.append('\t')
                elif nxt == '`': buf.append('`')
                elif nxt == '{': buf.append('{')
                elif nxt == '\\': buf.append('\\')
                elif nxt is None: raise SyntaxError("Unterminated escape in interpolated string")
                else: buf.append('\\'); buf.append(nxt)
            else:
                buf.append(self.advance())
