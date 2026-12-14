import re
from typing import List, Tuple

# Token patterns (Rules for recognizing words)
TOKEN_SPECIFICATIONS = [
    ("KEYWORD",    r"\b(GET|FROM|WHERE|AND|OR|ORDER|BY|LIMIT|ASC|DESC|CONTAINS)\b"),
    ("NUMBER",     r"\b\d+(\.\d+)?\b"),
    ("STRING",     r"'[^']*'|\"[^\"]*\""),
    ("IDENTIFIER", r"\b[a-zA-Z_][a-zA-Z0-9_]*\b"),
    ("OPERATOR",   r"(>=|<=|!=|=|>|<)"),
    ("COMMA",      r","),
    ("WHITESPACE", r"\s+"),
]

def tokenize(query: str) -> List[Tuple[str, str]]:
    """
    Takes a raw query string and chops it into tagged tokens.
    Example: "GET amount" -> [('KEYWORD', 'GET'), ('IDENTIFIER', 'amount')]
    """
    tokens = []
    position = 0
    
    while position < len(query):
        match = None
        for token_type, pattern in TOKEN_SPECIFICATIONS:
            # Match pattern from the current position
            regex = re.compile(pattern, re.IGNORECASE)
            match = regex.match(query, position)
            if match:
                value = match.group(0)
                # Skip whitespace, keep all meaningful tokens
                if token_type != "WHITESPACE":
                    tokens.append((token_type, value))
                position = match.end()
                break
        
        # If no pattern matches, there's an illegal character
        if not match:
            raise SyntaxError(
                f"Lexer Error: Unexpected character '{query[position]}' at position {position}"
            )
            
    return tokens


if __name__ == "__main__":
    # 1. Read the input query
    with open("input.txt", "r") as f:
        query_text = f.read().strip()

    print(f"--- Raw Query ---\n{query_text}\n")
    
    # 2. Chop into tokens
    tokens = tokenize(query_text)
    
    # 3. Print tagged tokens
    print("--- Chopped Tokens ---")
    for token_type, val in tokens:
        print(f"{token_type:<12} : {val}")