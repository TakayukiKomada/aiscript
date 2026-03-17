"""AISCRIPT v3 Parser — v1 port with requires/ensures support."""

from .lexer import Token, TokenType
from .ast import *


class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.pos = 0

    def peek(self) -> Token:
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return Token(TokenType.EOF)

    def advance(self) -> Token:
        tok = self.peek()
        self.pos += 1
        return tok

    def expect(self, ttype: TokenType) -> Token:
        tok = self.advance()
        if tok.type != ttype:
            raise SyntaxError(f"Expected {ttype.name}, got {tok.type.name} at pos {self.pos}")
        return tok

    def skip_newlines(self):
        while self.peek().type == TokenType.NEWLINE:
            self.advance()

    # ── Top-level ──
    def parse_program(self) -> list:
        stmts = []
        self.skip_newlines()
        while self.peek().type != TokenType.EOF:
            stmts.append(self.parse_statement())
            self.skip_newlines()
        return stmts

    def parse_block(self) -> list:
        self.expect(TokenType.LBRACE)
        stmts = []
        self.skip_newlines()
        while self.peek().type != TokenType.RBRACE:
            stmts.append(self.parse_statement())
            self.skip_newlines()
        self.expect(TokenType.RBRACE)
        return stmts

    # ── Statements ──
    def parse_statement(self):
        t = self.peek().type
        if t == TokenType.DOLLAR:
            return self.parse_fn_def()
        elif t == TokenType.DECLARE:
            return self.parse_declare()
        elif t == TokenType.AUTO_SPEC:
            return self.parse_auto_spec()
        elif t == TokenType.CLOVER:
            return self.parse_clover_check()
        elif t == TokenType.QUESTION:
            return self.parse_if()
        elif t == TokenType.TILDE:
            return self.parse_while()
        elif t == TokenType.AT:
            return self.parse_for()
        elif t == TokenType.CARET:
            return self.parse_return()
        elif t == TokenType.BANG:
            return self.parse_print()
        elif t == TokenType.GUARD:
            return self.parse_guard()
        else:
            expr = self.parse_expr()
            # Check for swap: ident <=> ident
            if self.peek().type == TokenType.SWAP:
                if isinstance(expr, Ident):
                    self.advance()  # consume <=>
                    right = self.parse_expr()
                    if isinstance(right, Ident):
                        return Swap(expr.name, right.name)
                    raise SyntaxError(f"Swap requires two variable names")
                raise SyntaxError(f"Swap requires a variable name on the left")
            # Check for conditional assign: ident ?= expr, default
            if self.peek().type == TokenType.QUESTION_EQ:
                if isinstance(expr, Ident):
                    self.advance()  # consume ?=
                    val_expr = self.parse_expr()
                    self.expect(TokenType.COMMA)
                    default = self.parse_expr()
                    return CondAssign(expr.name, val_expr, default)
                raise SyntaxError(f"Conditional assign requires a variable name")
            # Check for assignment
            if self.peek().type == TokenType.EQ:
                if isinstance(expr, Ident):
                    self.advance()  # consume =
                    value = self.parse_expr()
                    return Assign(expr.name, value)
                elif isinstance(expr, Index):
                    self.advance()  # consume =
                    value = self.parse_expr()
                    return IndexAssign(expr.array, expr.index, value)
            return expr

    def parse_fn_def(self):
        """Parse: $name(params) [->type] [desc("...")] [requires(cond)]* [ensures(cond)]* [guard(cond,fallback)]* { body }
        
        Params can have optional type hints: $add(a:int, b:int)->int { ... }
        Guard clauses are syntactic sugar — they get prepended to the function body as
        ?(!(cond)){ ^fallback }
        """
        self.advance()  # consume $
        name_tok = self.expect(TokenType.IDENT)
        name = name_tok.value
        self.expect(TokenType.LPAREN)
        params = self.parse_typed_param_list()
        self.expect(TokenType.RPAREN)

        # Optional return type hint: ->type
        return_type = None
        if self.peek().type == TokenType.ARROW:
            self.advance()
            return_type = self._parse_type_hint()

        # Parse optional desc, contracts and guards (may be on next lines)
        requires = []
        ensures = []
        guards = []
        desc_text = None
        self.skip_newlines()
        while self.peek().type in (TokenType.REQUIRES, TokenType.ENSURES, TokenType.GUARD, TokenType.DESC):
            kind = self.advance().type
            self.expect(TokenType.LPAREN)
            if kind == TokenType.DESC:
                desc_tok = self.expect(TokenType.STR)
                desc_text = desc_tok.value
                self.expect(TokenType.RPAREN)
            elif kind == TokenType.GUARD:
                cond = self.parse_expr()
                self.expect(TokenType.COMMA)
                fallback = self.parse_expr()
                self.expect(TokenType.RPAREN)
                guards.append(Guard(cond, fallback))
            else:
                cond = self.parse_expr()
                self.expect(TokenType.RPAREN)
                contract = Contract(
                    kind="requires" if kind == TokenType.REQUIRES else "ensures",
                    expr=cond
                )
                if kind == TokenType.REQUIRES:
                    requires.append(contract)
                else:
                    ensures.append(contract)
            self.skip_newlines()

        body = self.parse_block()
        
        # Prepend guard clauses to body as early returns
        if guards:
            guard_stmts = []
            for g in guards:
                # guard(cond, fallback) → ?(!(cond)){ ^fallback }
                neg_cond = UnaryOpExpr(UnaryOp.NOT, g.condition)
                guard_stmts.append(If(neg_cond, [Return(g.fallback)]))
            body = guard_stmts + body
        
        return FnDef(name, params, body, requires, ensures, return_type, desc_text)

    def parse_guard(self):
        """Parse standalone guard statement: guard(cond, fallback)
        Desugars to: ?(!(cond)){ ^fallback }
        """
        self.advance()  # consume 'guard'
        self.expect(TokenType.LPAREN)
        cond = self.parse_expr()
        self.expect(TokenType.COMMA)
        fallback = self.parse_expr()
        self.expect(TokenType.RPAREN)
        neg_cond = UnaryOpExpr(UnaryOp.NOT, cond)
        return If(neg_cond, [Return(fallback)])

    def parse_declare(self):
        """Parse: declare $name(params) [->type] [desc("...")] [requires(cond)]* [ensures(cond)]*
        
        No body — this is a specification-only declaration.
        """
        self.advance()  # consume 'declare'
        self.expect(TokenType.DOLLAR)
        name_tok = self.expect(TokenType.IDENT)
        name = name_tok.value
        self.expect(TokenType.LPAREN)
        params = self.parse_typed_param_list()
        self.expect(TokenType.RPAREN)

        # Optional return type hint
        return_type = None
        if self.peek().type == TokenType.ARROW:
            self.advance()
            return_type = self._parse_type_hint()

        # Parse optional desc and contracts
        requires = []
        ensures = []
        desc_text = None
        self.skip_newlines()
        while self.peek().type in (TokenType.REQUIRES, TokenType.ENSURES, TokenType.DESC):
            kind = self.advance().type
            self.expect(TokenType.LPAREN)
            if kind == TokenType.DESC:
                desc_tok = self.expect(TokenType.STR)
                desc_text = desc_tok.value
                self.expect(TokenType.RPAREN)
            else:
                cond = self.parse_expr()
                self.expect(TokenType.RPAREN)
                contract = Contract(
                    kind="requires" if kind == TokenType.REQUIRES else "ensures",
                    expr=cond
                )
                if kind == TokenType.REQUIRES:
                    requires.append(contract)
                else:
                    ensures.append(contract)
            self.skip_newlines()

        return Declare(name, params, requires, ensures, return_type, desc_text)

    def parse_auto_spec(self):
        """Parse: auto_spec $name(params) [->type] desc("...")
        
        Self-Spec: LLM generates the declare (requires/ensures) from the desc.
        The evaluator stores this as an AutoSpec node for external toolchain processing.
        """
        self.advance()  # consume 'auto_spec'
        self.expect(TokenType.DOLLAR)
        name_tok = self.expect(TokenType.IDENT)
        name = name_tok.value
        self.expect(TokenType.LPAREN)
        params = self.parse_typed_param_list()
        self.expect(TokenType.RPAREN)

        # Optional return type hint
        return_type = None
        if self.peek().type == TokenType.ARROW:
            self.advance()
            return_type = self._parse_type_hint()

        # desc is required for auto_spec
        self.skip_newlines()
        desc_text = ""
        if self.peek().type == TokenType.DESC:
            self.advance()  # consume 'desc'
            self.expect(TokenType.LPAREN)
            desc_tok = self.expect(TokenType.STR)
            desc_text = desc_tok.value
            self.expect(TokenType.RPAREN)
        else:
            raise SyntaxError(f"auto_spec requires a desc() clause at pos {self.pos}")

        return AutoSpec(name, params, return_type, desc_text)

    def parse_clover_check(self):
        """Parse: clover(fn_name)
        
        Triangular consistency check on the named function.
        """
        self.advance()  # consume 'clover'
        self.expect(TokenType.LPAREN)
        name_tok = self.expect(TokenType.IDENT)
        self.expect(TokenType.RPAREN)
        return CloverCheck(name_tok.value)

    def parse_typed_param_list(self) -> list:
        """Parse parameter list with optional type hints: (a:int, b:float, c)"""
        params = []
        if self.peek().type == TokenType.RPAREN:
            return params
        params.append(self._parse_one_param())
        while self.peek().type == TokenType.COMMA:
            self.advance()
            params.append(self._parse_one_param())
        return params

    def _parse_one_param(self) -> 'Param':
        """Parse a single parameter, optionally with type hint: name or name:type"""
        tok = self.expect(TokenType.IDENT)
        type_hint = None
        if self.peek().type == TokenType.COLON:
            self.advance()  # consume :
            type_hint = self._parse_type_hint()
        return Param(tok.value, type_hint)

    def _parse_type_hint(self) -> 'TypeHint':
        """Parse a type name: int, float, str, bool, array"""
        tok = self.expect(TokenType.IDENT)
        valid_types = {"int", "float", "str", "bool", "array"}
        if tok.value not in valid_types:
            raise SyntaxError(f"Unknown type '{tok.value}' at pos {self.pos}. Valid types: {valid_types}")
        return TypeHint(tok.value)

    def parse_if(self):
        self.advance()  # consume ?
        self.expect(TokenType.LPAREN)
        condition = self.parse_expr()
        self.expect(TokenType.RPAREN)
        then_branch = self.parse_block()

        elif_chains = []
        else_branch = None

        while self.peek().type == TokenType.COLON:
            self.advance()
            if self.peek().type == TokenType.LPAREN:
                self.expect(TokenType.LPAREN)
                elif_cond = self.parse_expr()
                self.expect(TokenType.RPAREN)
                elif_body = self.parse_block()
                elif_chains.append((elif_cond, elif_body))
            else:
                else_branch = self.parse_block()
                break

        return If(condition, then_branch, else_branch, elif_chains)

    def parse_while(self):
        self.advance()
        self.expect(TokenType.LPAREN)
        condition = self.parse_expr()
        self.expect(TokenType.RPAREN)
        body = self.parse_block()
        return While(condition, body)

    def parse_for(self):
        self.advance()
        self.expect(TokenType.LPAREN)
        var_tok = self.expect(TokenType.IDENT)
        self.expect(TokenType.COMMA)
        iterable = self.parse_expr()
        self.expect(TokenType.RPAREN)
        body = self.parse_block()
        return For(var_tok.value, iterable, body)

    def parse_return(self):
        self.advance()
        return Return(self.parse_expr())

    def parse_print(self):
        self.advance()
        self.expect(TokenType.LPAREN)
        expr = self.parse_expr()
        self.expect(TokenType.RPAREN)
        return Print(expr)

    # ── Expression precedence chain ──
    def parse_expr(self):
        return self.parse_pipe()

    def parse_pipe(self):
        """Parse pipe operator: expr |> fn (left-associative, lowest precedence)"""
        left = self.parse_or()
        while self.peek().type == TokenType.PIPE_GT:
            self.advance()
            right = self.parse_or()
            left = Pipe(left, right)
        return left

    def parse_or(self):
        left = self.parse_and()
        while self.peek().type == TokenType.PIPE:
            self.advance()
            right = self.parse_and()
            left = BinOpExpr(BinOp.OR, left, right)
        return left

    def parse_and(self):
        left = self.parse_comparison()
        while self.peek().type == TokenType.AMPERSAND:
            self.advance()
            right = self.parse_comparison()
            left = BinOpExpr(BinOp.AND, left, right)
        return left

    def parse_comparison(self):
        left = self.parse_range()
        ops = {
            TokenType.EQEQ: BinOp.EQ, TokenType.BANGEQ: BinOp.NEQ,
            TokenType.LT: BinOp.LT, TokenType.GT: BinOp.GT,
            TokenType.LTEQ: BinOp.LTE, TokenType.GTEQ: BinOp.GTE,
        }
        while self.peek().type in ops:
            op = ops[self.advance().type]
            right = self.parse_range()
            left = BinOpExpr(op, left, right)
        return left

    def parse_range(self):
        left = self.parse_concat()
        if self.peek().type == TokenType.DOT_DOT:
            self.advance()
            right = self.parse_concat()
            return Range(left, right)
        return left

    def parse_concat(self):
        left = self.parse_addition()
        while self.peek().type == TokenType.PLUS_PLUS:
            self.advance()
            right = self.parse_addition()
            left = Concat(left, right)
        return left

    def parse_addition(self):
        left = self.parse_multiplication()
        while self.peek().type in (TokenType.PLUS, TokenType.MINUS):
            op = BinOp.ADD if self.advance().type == TokenType.PLUS else BinOp.SUB
            right = self.parse_multiplication()
            left = BinOpExpr(op, left, right)
        return left

    def parse_multiplication(self):
        left = self.parse_power()
        ops = {TokenType.STAR: BinOp.MUL, TokenType.SLASH: BinOp.DIV, TokenType.DOUBLE_SLASH: BinOp.IDIV, TokenType.PERCENT: BinOp.MOD}
        while self.peek().type in ops:
            op = ops[self.advance().type]
            right = self.parse_power()
            left = BinOpExpr(op, left, right)
        return left

    def parse_power(self):
        base = self.parse_unary()
        if self.peek().type == TokenType.DOUBLE_STAR:
            self.advance()
            exp = self.parse_unary()
            return BinOpExpr(BinOp.POW, base, exp)
        return base

    def parse_unary(self):
        if self.peek().type == TokenType.MINUS:
            self.advance()
            return UnaryOpExpr(UnaryOp.NEG, self.parse_postfix())
        if self.peek().type == TokenType.HASH:
            self.advance()
            return Len(self.parse_postfix())
        return self.parse_postfix()

    def parse_postfix(self):
        expr = self.parse_primary()
        while True:
            if self.peek().type == TokenType.LBRACKET:
                self.advance()
                if self.peek().type == TokenType.COLON:
                    self.advance()
                    end = self.parse_expr() if self.peek().type != TokenType.RBRACKET else None
                    self.expect(TokenType.RBRACKET)
                    expr = Slice(expr, None, end)
                else:
                    idx = self.parse_expr()
                    if self.peek().type == TokenType.COLON:
                        self.advance()
                        end = self.parse_expr() if self.peek().type != TokenType.RBRACKET else None
                        self.expect(TokenType.RBRACKET)
                        expr = Slice(expr, idx, end)
                    else:
                        self.expect(TokenType.RBRACKET)
                        expr = Index(expr, idx)
            elif self.peek().type == TokenType.DBL_GT:
                self.advance()
                self.expect(TokenType.LPAREN)
                func = self.parse_expr()
                self.expect(TokenType.RPAREN)
                expr = Map(expr, func)
            elif self.peek().type == TokenType.DBL_LT:
                self.advance()
                self.expect(TokenType.LPAREN)
                func = self.parse_expr()
                self.expect(TokenType.RPAREN)
                expr = Filter(expr, func)
            elif self.peek().type == TokenType.REDUCE:
                self.advance()
                self.expect(TokenType.LPAREN)
                func = self.parse_expr()
                self.expect(TokenType.COMMA)
                init = self.parse_expr()
                self.expect(TokenType.RPAREN)
                expr = Reduce(expr, func, init)
            elif self.peek().type == TokenType.PUSH:
                self.advance()
                val = self.parse_addition()
                expr = Push(expr, val)
            elif self.peek().type == TokenType.ACCUM:
                self.advance()
                init = self.parse_addition()
                expr = Accumulate(expr, init)
            else:
                break
        return expr

    def parse_primary(self):
        tok = self.peek()
        if tok.type == TokenType.INT:
            self.advance(); return IntLit(tok.value)
        elif tok.type == TokenType.FLOAT:
            self.advance(); return FloatLit(tok.value)
        elif tok.type == TokenType.STR:
            self.advance(); return StrLit(tok.value)
        elif tok.type == TokenType.BOOL:
            self.advance(); return BoolLit(tok.value)
        elif tok.type in (TokenType.NULL, TokenType.UNDERSCORE):
            self.advance(); return NullLit()
        elif tok.type == TokenType.IDENT:
            self.advance()
            name = tok.value
            if self.peek().type == TokenType.LPAREN:
                self.advance()
                args = self.parse_arg_list()
                self.expect(TokenType.RPAREN)
                return FnCall(name, args)
            return Ident(name)
        elif tok.type == TokenType.LPAREN:
            self.advance()
            expr = self.parse_expr()
            self.expect(TokenType.RPAREN)
            return expr
        elif tok.type == TokenType.LBRACKET:
            return self.parse_array()
        elif tok.type == TokenType.BACKSLASH:
            return self.parse_lambda()
        elif tok.type == TokenType.DBL_QUESTION:
            return self.parse_match()
        # Contract builtins usable as function calls in expressions
        elif tok.type in (TokenType.SORTED, TokenType.NONEMPTY, TokenType.TYPEOF, TokenType.INRANGE):
            self.advance()
            name = tok.type.name.lower()
            if self.peek().type == TokenType.LPAREN:
                self.advance()
                args = self.parse_arg_list()
                self.expect(TokenType.RPAREN)
                return FnCall(name, args)
            return Ident(name)
        # v3.2: Interpolated string `hello {name}`
        elif tok.type == TokenType.BACKTICK:
            return self.parse_interpolated_string()
        else:
            raise SyntaxError(f"Unexpected token {tok.type.name} at pos {self.pos}")

    def parse_array(self):
        self.advance()  # consume [
        elems = []
        if self.peek().type != TokenType.RBRACKET:
            elems.append(self.parse_expr())
            while self.peek().type == TokenType.COMMA:
                self.advance()
                if self.peek().type == TokenType.RBRACKET:
                    break
                elems.append(self.parse_expr())
        self.expect(TokenType.RBRACKET)
        return ArrayLit(elems)

    def parse_lambda(self):
        self.advance()  # consume \
        self.expect(TokenType.LPAREN)
        params = self._parse_simple_param_list()
        self.expect(TokenType.RPAREN)
        self.expect(TokenType.ARROW)
        body = self.parse_expr()
        return Lambda(params, body)

    def _parse_simple_param_list(self) -> list:
        """Parse untyped param list for lambdas: (x, y, z)"""
        params = []
        if self.peek().type == TokenType.RPAREN:
            return params
        tok = self.expect(TokenType.IDENT)
        params.append(tok.value)
        while self.peek().type == TokenType.COMMA:
            self.advance()
            tok = self.expect(TokenType.IDENT)
            params.append(tok.value)
        return params

    def parse_match(self):
        self.advance()  # consume ??
        expr = self.parse_primary()
        self.expect(TokenType.LBRACE)
        arms = []
        self.skip_newlines()
        while self.peek().type != TokenType.RBRACE:
            pattern = self.parse_primary()
            self.expect(TokenType.ARROW)
            result = self.parse_expr()
            arms.append((pattern, result))
            if self.peek().type == TokenType.COMMA:
                self.advance()
            self.skip_newlines()
        self.expect(TokenType.RBRACE)
        return Match(expr, arms)

    def parse_arg_list(self) -> list:
        args = []
        if self.peek().type == TokenType.RPAREN:
            return args
        args.append(self.parse_expr())
        while self.peek().type == TokenType.COMMA:
            self.advance()
            args.append(self.parse_expr())
        return args

    def parse_interpolated_string(self):
        """Parse: `hello {name}, age {1+2}`
        
        Lexer emits: BACKTICK STR LBRACE expr_tokens RBRACE STR ... BACKTICK
        We assemble into InterpolatedStr with parts list.
        """
        self.expect(TokenType.BACKTICK)  # opening
        parts = []
        while self.peek().type != TokenType.BACKTICK:
            if self.peek().type == TokenType.STR:
                tok = self.advance()
                parts.append(StrLit(tok.value))
            elif self.peek().type == TokenType.LBRACE:
                self.advance()  # consume {
                expr = self.parse_expr()
                self.expect(TokenType.RBRACE)
                parts.append(expr)
            else:
                raise SyntaxError(
                    f"Unexpected token {self.peek().type.name} in interpolated string at pos {self.pos}")
        self.expect(TokenType.BACKTICK)  # closing
        return InterpolatedStr(parts)
