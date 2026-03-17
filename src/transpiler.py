"""
Python → AISCRIPT Automatic Transpiler
========================================
Converts Python function definitions to AISCRIPT syntax.
Uses Python's built-in AST module to parse source code.

Mapping:
  def f(x):      → $f(x){
  if/elif/else   → ?(){}:(){}:{}
  while          → ~(){}
  for x in r:    → @(x, r){}
  return         → ^
  print()        → !()
  len()          → #
  True/False     → true/false
  None           → _
  and/or/not     → & | !
  ==, !=, etc    → ==, !=, etc
"""

import ast
import textwrap


class AISCRIPTTranspiler(ast.NodeVisitor):
    def __init__(self):
        self.indent = 0
    
    def transpile(self, source: str) -> str:
        """Transpile a Python source string to AISCRIPT."""
        tree = ast.parse(textwrap.dedent(source))
        lines = []
        for node in tree.body:
            lines.append(self.visit(node))
        return '\n'.join(lines)
    
    def visit_FunctionDef(self, node):
        name = node.name
        args = node.args.args
        
        # Build typed param list
        param_parts = []
        for a in args:
            param_str = a.arg
            if a.annotation:
                type_name = self._convert_type_annotation(a.annotation)
                if type_name:
                    param_str += f':{type_name}'
            param_parts.append(param_str)
        
        # Return type annotation
        return_type = ''
        if node.returns:
            rtype = self._convert_type_annotation(node.returns)
            if rtype:
                return_type = f'->{rtype}'
        
        # Extract contracts from docstring
        requires = []
        ensures = []
        docstring = ast.get_docstring(node)
        if docstring:
            for line in docstring.split('\n'):
                line = line.strip()
                if line.startswith('Requires:'):
                    contract = line[len('Requires:'):].strip()
                    requires.append(self._convert_contract(contract))
                elif line.startswith('Ensures:'):
                    contract = line[len('Ensures:'):].strip()
                    ensures.append(self._convert_contract(contract))
        
        # Build function header
        params_str = ','.join(param_parts)
        contracts = ''
        for r in requires:
            contracts += f' requires({r})'
        for e in ensures:
            contracts += f' ensures({e})'
        
        # Build body (skip docstring)
        body_nodes = node.body
        if (body_nodes and isinstance(body_nodes[0], ast.Expr) and 
            isinstance(body_nodes[0].value, (ast.Constant, ast.Str))):
            body_nodes = body_nodes[1:]  # skip docstring
        
        # v3.2: Extract leading guard clauses (if-return-constant patterns)
        guards = ''
        remaining_body = []
        for stmt in body_nodes:
            if (not remaining_body and isinstance(stmt, ast.If) 
                and len(stmt.body) == 1 and isinstance(stmt.body[0], ast.Return)
                and not stmt.orelse
                and self._is_simple_constant(stmt.body[0].value)):
                cond = self.visit(stmt.test)
                fallback = self.visit(stmt.body[0].value)
                # Negate condition: guard(cond_true, fallback) means "if NOT cond, return fallback"
                # Python pattern is "if bad_cond: return fallback" → guard(!bad_cond, fallback)
                # But for simplicity, keep the Python condition negated inline
                guards += f' guard(({cond})==false,{fallback})'
            else:
                remaining_body.append(stmt)
        
        body = self._convert_body(remaining_body)
        return f'${name}({params_str}){return_type}{contracts}{guards}{{\n{body}\n}}'
    
    def _is_simple_constant(self, node):
        """Check if a node is a simple constant (number, string, None)."""
        if isinstance(node, ast.Constant):
            return True
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return isinstance(node.operand, ast.Constant)
        return False
    
    def _convert_type_annotation(self, node):
        """Convert Python type annotation to AISCRIPT type name."""
        if isinstance(node, ast.Name):
            type_map = {
                'int': 'int', 'float': 'float', 'str': 'str',
                'bool': 'bool', 'list': 'array',
            }
            return type_map.get(node.id)
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value  # string annotations like "int"
        return None
    
    def _convert_body(self, stmts):
        lines = []
        for stmt in stmts:
            lines.append(self.visit(stmt))
        return '\n'.join(lines)
    
    def visit_Return(self, node):
        if node.value is None:
            return '^_'
        return f'^{self.visit(node.value)}'
    
    def visit_Assign(self, node):
        target = self.visit(node.targets[0])
        value = self.visit(node.value)
        return f'{target}={value}'
    
    def visit_AugAssign(self, node):
        target = self.visit(node.target)
        op = self._binop(node.op)
        value = self.visit(node.value)
        return f'{target}={target}{op}{value}'
    
    def visit_If(self, node):
        cond = self.visit(node.test)
        then_body = self._convert_body(node.body)
        
        result = f'?({cond}){{\n{then_body}\n}}'
        
        # Handle elif chains
        orelse = node.orelse
        while orelse:
            if len(orelse) == 1 and isinstance(orelse[0], ast.If):
                elif_node = orelse[0]
                elif_cond = self.visit(elif_node.test)
                elif_body = self._convert_body(elif_node.body)
                result += f':({elif_cond}){{\n{elif_body}\n}}'
                orelse = elif_node.orelse
            else:
                else_body = self._convert_body(orelse)
                result += f':{{\n{else_body}\n}}'
                break
        
        return result
    
    def visit_While(self, node):
        cond = self.visit(node.test)
        body = self._convert_body(node.body)
        return f'~({cond}){{\n{body}\n}}'
    
    def visit_For(self, node):
        var = self.visit(node.target)
        iter_expr = self._convert_for_iterable(node.iter)
        body = self._convert_body(node.body)
        return f'@({var},{iter_expr}){{\n{body}\n}}'
    
    def _convert_for_iterable(self, node):
        """Convert range()/list iteration to AISCRIPT format."""
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id == 'range':
                args = [self.visit(a) for a in node.args]
                if len(args) == 1:
                    return f'0..{args[0]}'
                elif len(args) == 2:
                    return f'{args[0]}..{args[1]}'
                elif len(args) == 3:
                    # range with step - not directly supported, fall back
                    return f'{args[0]}..{args[1]}'
        return self.visit(node)
    
    def visit_Expr(self, node):
        return self.visit(node.value)
    
    def visit_Call(self, node):
        if isinstance(node.func, ast.Name):
            name = node.func.id
            args = [self.visit(a) for a in node.args]
            
            if name == 'print':
                return f'!({",".join(args)})'
            if name == 'len':
                return f'#{args[0]}'
            if name == 'str':
                return f'str({args[0]})' if args else '""'
            if name == 'range':
                if len(args) == 1:
                    return f'0..{args[0]}'
                return f'{args[0]}..{args[1]}'
            if name == 'isinstance':
                val = args[0] if args else '_'
                type_map = {'int': '"int"', 'float': '"float"', 'str': '"str"',
                           'bool': '"bool"', 'list': '"array"'}
                if len(args) > 1:
                    type_str = type_map.get(args[1], f'"{args[1]}"')
                    return f'typeof({val},{type_str})'
                return f'typeof({val},"int")'
            # v3.2: sum() → +=> shorthand
            if name == 'sum' and len(args) == 1:
                return f'{args[0]}+=>0'
            # v3.2: min/max/abs are builtins — pass through
            if name in ('min', 'max', 'abs'):
                return f'{name}({",".join(args)})'
            
            return f'{name}({",".join(args)})'
        
        if isinstance(node.func, ast.Attribute):
            obj = self.visit(node.func.value)
            method = node.func.attr
            args = [self.visit(a) for a in node.args]
            
            # v3.2: .append() → <+ push operator
            if method == 'append':
                return f'{obj}<+{",".join(args)}'
            
            return f'{obj}.{method}({",".join(args)})'
        
        return f'{self.visit(node.func)}({",".join(self.visit(a) for a in node.args)})'
    
    def visit_BoolOp(self, node):
        op = '&' if isinstance(node.op, ast.And) else '|'
        values = [self.visit(v) for v in node.values]
        return f' {op} '.join(values)
    
    def visit_BinOp(self, node):
        left = self.visit(node.left)
        right = self.visit(node.right)
        op = self._binop(node.op)
        return f'{left}{op}{right}'
    
    def visit_UnaryOp(self, node):
        operand = self.visit(node.operand)
        if isinstance(node.op, ast.Not):
            return f'({operand}==false)'
        if isinstance(node.op, ast.USub):
            return f'-{operand}'
        return operand
    
    def visit_Compare(self, node):
        result = self.visit(node.left)
        for op, comparator in zip(node.ops, node.comparators):
            cmp_op = self._cmpop(op)
            result += f'{cmp_op}{self.visit(comparator)}'
        return result
    
    def visit_Subscript(self, node):
        obj = self.visit(node.value)
        if isinstance(node.slice, ast.Slice):
            lower = self.visit(node.slice.lower) if node.slice.lower else ''
            upper = self.visit(node.slice.upper) if node.slice.upper else ''
            return f'{obj}[{lower}:{upper}]'
        idx = self.visit(node.slice)
        return f'{obj}[{idx}]'
    
    def visit_List(self, node):
        elems = [self.visit(e) for e in node.elts]
        return f'[{",".join(elems)}]'
    
    def visit_Tuple(self, node):
        # Tuple assignment: a, b = b, a → need special handling
        elems = [self.visit(e) for e in node.elts]
        return f'[{",".join(elems)}]'
    
    def visit_Name(self, node):
        name_map = {'True': 'true', 'False': 'false', 'None': '_'}
        return name_map.get(node.id, node.id)
    
    def visit_Constant(self, node):
        if node.value is True: return 'true'
        if node.value is False: return 'false'
        if node.value is None: return '_'
        if isinstance(node.value, str): return f'"{node.value}"'
        return str(node.value)
    
    def visit_NameConstant(self, node):  # Python 3.7 compat
        if node.value is True: return 'true'
        if node.value is False: return 'false'
        if node.value is None: return '_'
        return str(node.value)
    
    def visit_Num(self, node):  # Python 3.7 compat
        return str(node.n)
    
    def visit_Str(self, node):  # Python 3.7 compat
        return f'"{node.s}"'
    
    def visit_IfExp(self, node):
        # Ternary: x if cond else y → not directly supported, expand
        cond = self.visit(node.test)
        body = self.visit(node.body)
        orelse = self.visit(node.orelse)
        return f'?({cond}){{{body}}}:{{{orelse}}}'
    
    def visit_Lambda(self, node):
        params = [a.arg for a in node.args.args]
        body = self.visit(node.body)
        return f'\\({",".join(params)})->{body}'
    
    def visit_ListComp(self, node):
        # [expr for x in iter] → iter >> (\(x)->expr)
        gen = node.generators[0]
        var = self.visit(gen.target)
        iter_expr = self.visit(gen.iter)
        elem = self.visit(node.elt)
        
        if gen.ifs:
            # [expr for x in iter if cond] → iter << (\(x)->cond) >> (\(x)->expr)
            cond = self.visit(gen.ifs[0])
            return f'{iter_expr}<<(\\({var})->{cond})>>(\\({var})->{elem})'
        
        return f'{iter_expr}>>(\\({var})->{elem})'

    def visit_JoinedStr(self, node):
        """Convert Python f-string to AISCRIPT backtick interpolation.
        f"hello {name}, age {age}" → `hello {name}, age {age}`
        """
        parts = []
        for v in node.values:
            if isinstance(v, ast.Constant) and isinstance(v.value, str):
                parts.append(v.value)
            elif isinstance(v, ast.FormattedValue):
                expr = self.visit(v.value)
                parts.append('{' + expr + '}')
            else:
                parts.append(self.visit(v))
        return '`' + ''.join(parts) + '`'
    
    def generic_visit(self, node):
        return f'/* unsupported: {type(node).__name__} */'
    
    def _binop(self, op):
        ops = {
            ast.Add: '+', ast.Sub: '-', ast.Mult: '*', ast.Div: '/',
            ast.FloorDiv: '//', ast.Mod: '%', ast.Pow: '**',
        }
        return ops.get(type(op), '?')
    
    def _cmpop(self, op):
        ops = {
            ast.Eq: '==', ast.NotEq: '!=', ast.Lt: '<', ast.Gt: '>',
            ast.LtE: '<=', ast.GtE: '>=',
        }
        return ops.get(type(op), '==')
    
    def _convert_contract(self, contract_str):
        """Convert Python contract expression to AISCRIPT."""
        # Simple replacements
        result = contract_str
        result = result.replace('isinstance(', 'typeof(')
        result = result.replace(', int)', ', "int")')
        result = result.replace(', float)', ', "float")')
        result = result.replace(', str)', ', "str")')
        result = result.replace(', bool)', ', "bool")')
        result = result.replace(', list)', ', "array")')
        result = result.replace('len(', '#(')
        result = result.replace(' and ', ' & ')
        result = result.replace(' or ', ' | ')
        result = result.replace('True', 'true')
        result = result.replace('False', 'false')
        result = result.replace('None', '_')
        return result


def transpile(python_source: str) -> str:
    """Convenience function to transpile Python to AISCRIPT."""
    t = AISCRIPTTranspiler()
    return t.transpile(python_source)


if __name__ == '__main__':
    # Test with our benchmark functions
    test_cases = [
        '''
def fizzbuzz(n):
    if n % 15 == 0:
        return "FizzBuzz"
    elif n % 3 == 0:
        return "Fizz"
    elif n % 5 == 0:
        return "Buzz"
    else:
        return str(n)
''',
        '''
def fibonacci(n):
    if n < 2:
        return n
    return fibonacci(n - 1) + fibonacci(n - 2)
''',
        '''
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
''',
        '''
def factorial(n):
    """
    Requires: isinstance(n, int)
    Requires: n >= 0
    Ensures: isinstance(result, int) and result >= 1
    """
    if n <= 1:
        return 1
    return n * factorial(n - 1)
''',
        '''
def gcd(a, b):
    while b != 0:
        temp = b
        b = a % b
        a = temp
    return a
''',
    ]
    
    t = AISCRIPTTranspiler()
    for i, src in enumerate(test_cases):
        print(f'--- Test {i+1} ---')
        print('Python:')
        print(src.strip())
        print('\nAISCRIPT:')
        print(t.transpile(src))
        print()
