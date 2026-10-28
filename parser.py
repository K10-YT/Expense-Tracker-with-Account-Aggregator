import json
from typing import List, Tuple, Dict, Any
from lexer import tokenize

class QueryParser:
    def __init__(self, tokens: List[Tuple[str, str]]):
        self.tokens = tokens
        self.pos = 0

    def peek(self) -> Tuple[str, str]:
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return ("EOF", "")

    def consume(self, expected_type: str = None, expected_value: str = None) -> Tuple[str, str]:
        token = self.peek()
        token_type, token_val = token

        if token_type == "EOF":
            raise SyntaxError("Unexpected end of query.")

        if expected_type and token_type != expected_type:
            raise SyntaxError(
                f"Expected {expected_type}, but found {token_type} ('{token_val}') at index {self.pos}"
            )

        if expected_value and token_val.upper() != expected_value.upper():
            raise SyntaxError(
                f"Expected '{expected_value}', but found '{token_val}' at index {self.pos}"
            )

        self.pos += 1
        return token

    def _parse_single_condition(self) -> Dict[str, Any]:
        """Helper to parse a single 'field operator value' condition."""
        field = self.consume("IDENTIFIER")[1]
        op = self.consume("OPERATOR")[1]
        val_token = self.peek()

        if val_token[0] not in ("STRING", "NUMBER"):
            raise SyntaxError(f"Filter value must be a string or number, got {val_token[0]}")

        consumed_val = self.consume()
        val_type = consumed_val[0]
        val = consumed_val[1]

        if op == "=":
            op = "=="

        return {
            "field": field,
            "operator": op,
            "value": val,
            "is_numeric": (val_type == "NUMBER")
        }

    def parse(self) -> Dict[str, Any]:
        blueprint = {}

        # 1. Expect 'GET'
        self.consume("KEYWORD", "GET")
        blueprint["action"] = "GET"

        # 2. Extract fields
        fields = []
        token = self.consume("IDENTIFIER")
        fields.append(token[1])

        while self.peek()[0] == "COMMA":
            self.consume("COMMA")
            next_token = self.consume("IDENTIFIER")
            fields.append(next_token[1])

        blueprint["fields"] = fields

        # 3. Expect 'FROM <source>'
        self.consume("KEYWORD", "FROM")
        blueprint["source"] = self.consume("IDENTIFIER")[1]

        # 4. Parse WHERE with multiple AND conditions
        blueprint["filters"] = []
        if self.peek()[0] == "KEYWORD" and self.peek()[1].upper() == "WHERE":
            self.consume("KEYWORD", "WHERE")
            
            # First condition
            blueprint["filters"].append(self._parse_single_condition())

            # Additional AND conditions
            while self.peek()[0] == "KEYWORD" and self.peek()[1].upper() == "AND":
                self.consume("KEYWORD", "AND")
                blueprint["filters"].append(self._parse_single_condition())

        return blueprint


def parse_query(query: str) -> Dict[str, Any]:
    tokens = tokenize(query)
    parser = QueryParser(tokens)
    return parser.parse()


if __name__ == "__main__":
    with open("input.txt", "r") as f:
        query_text = f.read().strip()

    print("--- Instruction Blueprint ---")
    print(json.dumps(parse_query(query_text), indent=2))