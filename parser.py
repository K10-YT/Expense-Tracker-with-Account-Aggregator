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

    # pyrefly: ignore[bad-function-definition]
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
        field = self.consume("IDENTIFIER")[1]
        
        # Operator can be =, >, <, >=, <=, != OR the keyword CONTAINS
        if self.peek()[0] == "KEYWORD" and self.peek()[1].upper() == "CONTAINS":
            op = self.consume("KEYWORD", "CONTAINS")[1].upper()
        else:
            op = self.consume("OPERATOR")[1]
            if op == "=":
                op = "=="

        val_token = self.peek()
        if val_token[0] not in ("STRING", "NUMBER"):
            raise SyntaxError(f"Filter value must be a string or number, got {val_token[0]}")

        consumed_val = self.consume()
        val_type = consumed_val[0]
        val = consumed_val[1]

        return {
            "field": field,
            "operator": op,
            "value": val,
            "is_numeric": (val_type == "NUMBER" and op != "CONTAINS")
        }

    def parse(self) -> Dict[str, Any]:
        blueprint = {"order_by": None, "limit": None, "filters": []}

        # 1. GET <fields>
        self.consume("KEYWORD", "GET")
        # pyrefly: ignore[bad-assignment]
        blueprint["action"] = "GET"

        fields = []
        token = self.consume("IDENTIFIER")
        fields.append(token[1])

        while self.peek()[0] == "COMMA":
            self.consume("COMMA")
            next_token = self.consume("IDENTIFIER")
            fields.append(next_token[1])

        blueprint["fields"] = fields

        # 2. FROM <source>
        self.consume("KEYWORD", "FROM")
        # pyrefly: ignore[bad-assignment]
        blueprint["source"] = self.consume("IDENTIFIER")[1]

        # 3. Optional WHERE
        if self.peek()[0] == "KEYWORD" and self.peek()[1].upper() == "WHERE":
            self.consume("KEYWORD", "WHERE")
            blueprint["filters"].append(self._parse_single_condition())

            while self.peek()[0] == "KEYWORD" and self.peek()[1].upper() == "AND":
                self.consume("KEYWORD", "AND")
                blueprint["filters"].append(self._parse_single_condition())

       # 4. Optional ORDER BY <field> [ASC|DESC]
        if self.peek()[1].upper() == "ORDER":
            self.consume()  # Consume ORDER
            self.consume()  # Consume BY
            order_field = self.consume("IDENTIFIER")[1]
            direction = "ASC"
            if self.peek()[1].upper() in ("ASC", "DESC"):
                direction = self.consume()[1].upper()
            # pyrefly: ignore[bad-assignment]
            blueprint["order_by"] = {"field": order_field, "direction": direction}

        # 5. Optional LIMIT <number>
        if self.peek()[1].upper() == "LIMIT":
            self.consume()  # Consume LIMIT
            limit_val = int(self.consume("NUMBER")[1])
            # pyrefly: ignore[bad-assignment]
            blueprint["limit"] = limit_val

        return blueprint


def parse_query(query: str) -> Dict[str, Any]:
    tokens = tokenize(query)
    parser = QueryParser(tokens)
    return parser.parse()


if __name__ == "__main__":
    test_q = "GET merchant, amount FROM transactions WHERE type = 'DEBIT' AND merchant CONTAINS 'tea' ORDER BY amount DESC LIMIT 5"
    print(json.dumps(parse_query(test_q), indent=2))