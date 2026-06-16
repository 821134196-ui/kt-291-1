import math
from enum import Enum, auto
from typing import Any, Callable, Dict, List, Tuple


class TokenType(Enum):
    NUMBER = auto()
    IDENT = auto()
    STRING = auto()
    PLUS = auto()
    MINUS = auto()
    STAR = auto()
    SLASH = auto()
    LPAREN = auto()
    RPAREN = auto()
    COMMA = auto()
    GT = auto()
    LT = auto()
    GTE = auto()
    LTE = auto()
    EQ = auto()
    NEQ = auto()
    EOF = auto()


class Token:
    __slots__ = ("type", "value", "pos")

    def __init__(self, type: TokenType, value: Any, pos: int):
        self.type = type
        self.value = value
        self.pos = pos

    def __repr__(self):
        return f"Token({self.type}, {self.value!r})"


class Tokenizer:
    def __init__(self, text: str):
        self.text = text
        self.pos = 0

    def tokenize(self) -> List[Token]:
        tokens: List[Token] = []
        while self.pos < len(self.text):
            ch = self.text[self.pos]

            if ch.isspace():
                self.pos += 1
                continue

            if ch == "{":
                self.pos += 1
                start = self.pos
                while self.pos < len(self.text) and self.text[self.pos] != "}":
                    self.pos += 1
                if self.pos >= len(self.text):
                    raise SyntaxError(f"Unclosed brace at position {start - 1}")
                name = self.text[start : self.pos].strip()
                tokens.append(Token(TokenType.IDENT, name, start - 1))
                self.pos += 1
                continue

            if ch.isdigit() or (ch == "." and self.pos + 1 < len(self.text) and self.text[self.pos + 1].isdigit()):
                start = self.pos
                has_dot = False
                while self.pos < len(self.text) and (self.text[self.pos].isdigit() or (self.text[self.pos] == "." and not has_dot)):
                    if self.text[self.pos] == ".":
                        has_dot = True
                    self.pos += 1
                tokens.append(Token(TokenType.NUMBER, float(self.text[start : self.pos]), start))
                continue

            if ch.isalpha() or ch == "_":
                start = self.pos
                while self.pos < len(self.text) and (self.text[self.pos].isalnum() or self.text[self.pos] == "_"):
                    self.pos += 1
                tokens.append(Token(TokenType.IDENT, self.text[start : self.pos], start))
                continue

            if ch == '"':
                self.pos += 1
                start = self.pos
                while self.pos < len(self.text) and self.text[self.pos] != '"':
                    self.pos += 1
                if self.pos >= len(self.text):
                    raise SyntaxError(f"Unclosed string at position {start - 1}")
                tokens.append(Token(TokenType.STRING, self.text[start : self.pos], start - 1))
                self.pos += 1
                continue

            simple = {
                "+": TokenType.PLUS,
                "-": TokenType.MINUS,
                "*": TokenType.STAR,
                "/": TokenType.SLASH,
                "(": TokenType.LPAREN,
                ")": TokenType.RPAREN,
                ",": TokenType.COMMA,
            }
            if ch in simple:
                tokens.append(Token(simple[ch], ch, self.pos))
                self.pos += 1
                continue

            two_char = self.text[self.pos : self.pos + 2]
            if two_char == ">=":
                tokens.append(Token(TokenType.GTE, ">=", self.pos))
                self.pos += 2
                continue
            if two_char == "<=":
                tokens.append(Token(TokenType.LTE, "<=", self.pos))
                self.pos += 2
                continue
            if two_char == "==":
                tokens.append(Token(TokenType.EQ, "==", self.pos))
                self.pos += 2
                continue
            if two_char == "!=":
                tokens.append(Token(TokenType.NEQ, "!=", self.pos))
                self.pos += 2
                continue

            if ch == ">":
                tokens.append(Token(TokenType.GT, ">", self.pos))
                self.pos += 1
                continue
            if ch == "<":
                tokens.append(Token(TokenType.LT, "<", self.pos))
                self.pos += 1
                continue

            raise SyntaxError(f"Unexpected character '{ch}' at position {self.pos}")

        tokens.append(Token(TokenType.EOF, None, self.pos))
        return tokens


_COMPARISON_OPS = {TokenType.GT, TokenType.LT, TokenType.GTE, TokenType.LTE, TokenType.EQ, TokenType.NEQ}


class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0
        self.variables_referenced: set[str] = set()
        self.item_references: set[str] = set()

    def current(self) -> Token:
        return self.tokens[self.pos]

    def eat(self, type: TokenType) -> Token:
        token = self.current()
        if token.type != type:
            raise SyntaxError(f"Expected {type.name}, got {token.type.name} at position {token.pos}")
        self.pos += 1
        return token

    def parse(self):
        result = self.expression()
        self.eat(TokenType.EOF)
        return result

    def expression(self):
        return self.comparison()

    def comparison(self):
        left = self.addition()
        if self.current().type in _COMPARISON_OPS:
            op_token = self.current()
            self.pos += 1
            right = self.addition()
            return ("compare", op_token.value, left, right)
        return left

    def addition(self):
        left = self.multiplication()
        while self.current().type in (TokenType.PLUS, TokenType.MINUS):
            op_token = self.current()
            self.pos += 1
            right = self.multiplication()
            left = ("binop", op_token.value, left, right)
        return left

    def multiplication(self):
        left = self.unary()
        while self.current().type in (TokenType.STAR, TokenType.SLASH):
            op_token = self.current()
            self.pos += 1
            right = self.unary()
            left = ("binop", op_token.value, left, right)
        return left

    def unary(self):
        if self.current().type == TokenType.MINUS:
            self.pos += 1
            operand = self.unary()
            return ("unary", "-", operand)
        return self.primary()

    def primary(self):
        token = self.current()

        if token.type == TokenType.NUMBER:
            self.pos += 1
            return ("number", token.value)

        if token.type == TokenType.STRING:
            self.pos += 1
            return ("string", token.value)

        if token.type == TokenType.IDENT:
            name = token.value
            self.pos += 1
            if self.current().type == TokenType.LPAREN:
                return self._parse_call(name)
            self.variables_referenced.add(name)
            return ("var", name)

        if token.type == TokenType.LPAREN:
            self.pos += 1
            expr = self.expression()
            self.eat(TokenType.RPAREN)
            return expr

        raise SyntaxError(f"Unexpected token {token.type.name} at position {token.pos}")

    def _parse_call(self, name: str):
        self.eat(TokenType.LPAREN)
        args: list = []
        if self.current().type != TokenType.RPAREN:
            args.append(self.expression())
            while self.current().type == TokenType.COMMA:
                self.pos += 1
                args.append(self.expression())
        self.eat(TokenType.RPAREN)

        if name == "item" and args and args[0][0] == "string":
            self.item_references.add(args[0][1])

        return ("call", name, args)


_BUILTIN_FUNCTIONS: Dict[str, Callable] = {
    "max": lambda *a: max(a),
    "min": lambda *a: min(a),
    "round": lambda *a: round(a[0], int(a[1])) if len(a) >= 2 else round(a[0]),
    "abs": lambda *a: abs(a[0]),
    "floor": lambda *a: float(math.floor(a[0])),
    "ceil": lambda *a: float(math.ceil(a[0])),
    "if": lambda cond, t, f: t if cond else f,
}


class FormulaEngine:
    _custom_functions: Dict[str, Callable] = {}

    def __init__(self):
        self._functions: Dict[str, Callable] = {**_BUILTIN_FUNCTIONS, **self.__class__._custom_functions}
        self._item_resolver: Callable[[str], float] | None = None

    def set_item_resolver(self, resolver: Callable[[str], float]):
        self._item_resolver = resolver

    @classmethod
    def register_function(cls, name: str):
        def decorator(func: Callable):
            cls._custom_functions[name] = func
            return func
        return decorator

    def evaluate(self, formula: str, context: dict) -> Tuple[float, dict]:
        tokens = Tokenizer(formula).tokenize()
        parser = Parser(tokens)
        ast = parser.parse()

        variables_resolved: Dict[str, float] = {}
        steps: List[str] = []
        result = self._eval(ast, context, variables_resolved, steps)

        trace_info = {
            "formula_used": formula,
            "variables_resolved": variables_resolved,
            "steps": steps,
        }
        return (float(result), trace_info)

    def validate_formula(self, formula: str) -> List[str]:
        tokens = Tokenizer(formula).tokenize()
        parser = Parser(tokens)
        parser.parse()
        return sorted(parser.variables_referenced)

    def _eval(self, node: tuple, context: dict, variables_resolved: dict, steps: list):
        kind = node[0]

        if kind == "number":
            return node[1]

        if kind == "string":
            return node[1]

        if kind == "var":
            name = node[1]
            if name not in context:
                raise ValueError(f"Undefined variable: {name}")
            value = float(context[name])
            variables_resolved[name] = value
            return value

        if kind == "binop":
            return self._eval_binop(node, context, variables_resolved, steps)

        if kind == "unary":
            operand = self._eval(node[2], context, variables_resolved, steps)
            result = -operand
            steps.append(f"unary -{operand} = {result}")
            return result

        if kind == "compare":
            return self._eval_compare(node, context, variables_resolved, steps)

        if kind == "call":
            return self._eval_call(node, context, variables_resolved, steps)

        raise ValueError(f"Unknown node type: {kind}")

    def _eval_binop(self, node: tuple, context: dict, variables_resolved: dict, steps: list) -> float:
        _, op, left_node, right_node = node
        left = self._eval(left_node, context, variables_resolved, steps)
        right = self._eval(right_node, context, variables_resolved, steps)

        if op == "+":
            result = left + right
        elif op == "-":
            result = left - right
        elif op == "*":
            result = left * right
        elif op == "/":
            result = left / right if right != 0 else 0.0
        else:
            raise ValueError(f"Unknown operator: {op}")

        steps.append(f"{left} {op} {right} = {result}")
        return result

    def _eval_compare(self, node: tuple, context: dict, variables_resolved: dict, steps: list) -> float:
        _, op, left_node, right_node = node
        left = self._eval(left_node, context, variables_resolved, steps)
        right = self._eval(right_node, context, variables_resolved, steps)

        comparisons = {
            ">": lambda a, b: a > b,
            "<": lambda a, b: a < b,
            ">=": lambda a, b: a >= b,
            "<=": lambda a, b: a <= b,
            "==": lambda a, b: a == b,
            "!=": lambda a, b: a != b,
        }

        if op not in comparisons:
            raise ValueError(f"Unknown comparison operator: {op}")

        result = 1.0 if comparisons[op](left, right) else 0.0
        steps.append(f"{left} {op} {right} = {result}")
        return result

    def _eval_call(self, node: tuple, context: dict, variables_resolved: dict, steps: list):
        _, func_name, arg_nodes = node

        if func_name == "item":
            return self._eval_item(arg_nodes, context, variables_resolved, steps)

        if func_name not in self._functions:
            raise ValueError(f"Unknown function: {func_name}")

        evaluated_args = [self._eval(a, context, variables_resolved, steps) for a in arg_nodes]
        result = float(self._functions[func_name](*evaluated_args))
        args_display = ", ".join(str(a) for a in evaluated_args)
        steps.append(f"{func_name}({args_display}) = {result}")
        return result

    def _eval_item(self, arg_nodes: list, context: dict, variables_resolved: dict, steps: list) -> float:
        if not arg_nodes:
            raise ValueError("item() requires at least 1 argument")
        code = self._eval(arg_nodes[0], context, variables_resolved, steps)
        if not isinstance(code, str):
            raise ValueError(f"item() argument must be a string, got {type(code).__name__}")
        if self._item_resolver is None:
            raise ValueError("No item resolver configured; call set_item_resolver() first")
        result = float(self._item_resolver(code))
        steps.append(f'item("{code}") = {result}')
        return result
