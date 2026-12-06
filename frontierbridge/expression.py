"""Bounded interpreter for an intentionally small arithmetic repair benchmark.
Not a Python sandbox: no eval, exec, imports, calls, attributes or arbitrary code.
"""
import ast
import operator

BIN={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.FloorDiv:operator.floordiv,ast.Mod:operator.mod}
CMP={ast.Eq:operator.eq,ast.NotEq:operator.ne,ast.Lt:operator.lt,ast.LtE:operator.le,ast.Gt:operator.gt,ast.GtE:operator.ge}
MAX=10**9

def bound(v):
    if type(v) is bool: return v
    if type(v) is not int or abs(v)>MAX: raise ValueError('value outside bounded domain')
    return v

def compile_expression(text, names):
    if not isinstance(text,str) or not text.strip() or len(text)>1024: raise ValueError('invalid expression length')
    try: root=ast.parse(text.strip(),mode='eval').body
    except (SyntaxError, RecursionError) as e: raise ValueError('invalid expression syntax') from e
    if sum(1 for _ in ast.walk(root))>80: raise ValueError('expression too complex')
    def validate(n):
        if isinstance(n,ast.Constant): bound(n.value)
        elif isinstance(n,ast.Name) and n.id in names: pass
        elif isinstance(n,ast.BinOp) and type(n.op) in BIN: validate(n.left);validate(n.right)
        elif isinstance(n,ast.UnaryOp) and type(n.op) in (ast.USub,ast.UAdd,ast.Not): validate(n.operand)
        elif isinstance(n,ast.Compare) and len(n.ops)==1 and type(n.ops[0]) in CMP: validate(n.left);validate(n.comparators[0])
        elif isinstance(n,ast.IfExp): validate(n.test);validate(n.body);validate(n.orelse)
        elif isinstance(n,ast.BoolOp) and type(n.op) in (ast.And,ast.Or):
            for x in n.values: validate(x)
        else: raise ValueError('unsupported expression node')
    validate(root)
    def run(env):
        if set(env)!=set(names): raise ValueError('wrong arguments')
        for v in env.values(): bound(v)
        def go(n):
            if isinstance(n,ast.Constant): return n.value
            if isinstance(n,ast.Name): return env[n.id]
            if isinstance(n,ast.BinOp): return bound(BIN[type(n.op)](go(n.left),go(n.right)))
            if isinstance(n,ast.UnaryOp):
                v=go(n.operand)
                return bound(-v if isinstance(n.op,ast.USub) else (+v if isinstance(n.op,ast.UAdd) else not v))
            if isinstance(n,ast.Compare): return CMP[type(n.ops[0])](go(n.left),go(n.comparators[0]))
            if isinstance(n,ast.IfExp): return go(n.body if go(n.test) else n.orelse)
            if isinstance(n,ast.BoolOp):
                for x in n.values:
                    v=go(x)
                    if isinstance(n.op,ast.And) and not v or isinstance(n.op,ast.Or) and v: return v
                return v
            raise AssertionError('unreachable')
        return bound(go(root))
    return run
