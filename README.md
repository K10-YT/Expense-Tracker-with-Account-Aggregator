# FinTranspile -- RBI Account Aggregator Compiler Workbench

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.62-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)](https://streamlit.io)
[![Pandas](https://img.shields.io/badge/Pandas-2.x-150458?style=flat-square&logo=pandas&logoColor=white)](https://pandas.pydata.org)
[![Scikit-Learn](https://img.shields.io/badge/scikit--learn-Anomaly%20Engine-F7931E?style=flat-square&logo=scikit-learn&logoColor=white)](https://scikit-learn.org)
[![License](https://img.shields.io/badge/License-Academic%20Use-blueviolet?style=flat-square)](.)

> **University Project -- Compiler Design (CS Core)**
>
> A complete five-phase domain-specific compiler and visual workbench that
> transpiles SQL-like DSL queries and plain-English natural language into
> formally verified Abstract Syntax Trees, schema-validated symbol tables,
> optimized Intermediate Representations, and vectorized Pandas execution
> engines -- operating against real RBI Account Aggregator multi-bank data.

---

## Table of Contents

1. [Problem Statement](#1-problem-statement)
2. [Solution Architecture](#2-solution-architecture)
3. [Compiler Pipeline -- Five Phases](#3-compiler-pipeline--five-phases)
   - [Phase 1: Lexical Analysis](#phase-1-lexical-analysis-lexerpy)
   - [Phase 2A: Syntax Analysis & AST](#phase-2a-syntax-analysis--abstract-syntax-tree-parserpy--ast_nodespy)
   - [Phase 2B: Neuro-Symbolic Grammar Bridge](#phase-2b-neuro-symbolic-grammar-bridge-ai_compilerpy--nlp_enginepy)
   - [Phase 3: Semantic Analysis & Symbol Table](#phase-3-semantic-analysis--symbol-table-optimizerpy)
   - [Phase 4: IR Optimization](#phase-4-intermediate-representation-ir-optimization-optimizerpy)
   - [Phase 5: Target Code Generation](#phase-5-target-code-generation-generatorpy)
4. [Grammar Specification (BNF)](#4-grammar-specification-bnf)
5. [AST Node Hierarchy](#5-ast-node-hierarchy)
6. [Project Structure](#6-project-structure)
7. [Setup & Running](#7-setup--running)
8. [Query Examples](#8-query-examples)
9. [Data Pipeline](#9-data-pipeline)
10. [Design Decisions](#10-design-decisions)

---

## 1. Problem Statement

Raw financial payloads from the **RBI Account Aggregator (AA)** framework are
deeply nested, heterogeneous across institutions, and structurally inconsistent:

```json
{
  "Account": {
    "Transactions": {
      "Transaction": [
        {
          "amount": "1450.00",
          "type": "DEBIT",
          "narration": "UPI/SBI...",
          "txnTimestamp": "2024-01-15T10:30:00+05:30"
        }
      ]
    }
  }
}
```

**Challenges:**
- Multi-bank statements (SBI, IOB) use different CSV column layouts requiring normalization
- Amounts arrive as stringified floats (`"1450.00"`) requiring safe casting
- UPI narrations span multiple lines with inconsistent merchant naming
- Filtering, aggregating, and anomaly-flagging requires verbose Python boilerplate
- No formal query interface exists for non-technical financial auditors

---

## 2. Solution Architecture

**FinTranspile** accepts two input modes:

| Input Mode | Example |
|---|---|
| **Direct Grammar DSL** | `GET merchant, amount FROM transactions WHERE type = 'DEBIT' AND amount > 500` |
| **Natural Language** | `Show my debit spends above 500 in SBI` |

Both modes are transpiled through the same five-phase compiler pipeline into
executable Pandas code and a visual financial analytics dashboard.

```
+----------------------------------------------------------+
|           RAW QUERY INPUT (DSL / Natural Language)        |
+----------------------------+-----------------------------+
                             |
              +--------------v--------------+
              |       Input Classifier       |
              +-----------+--------+---------+
                          |        |
              Natural Language    Direct Grammar DSL
                          |        |
           +--------------v+      +v--------------+
           | NLP Engine     |      | Formal Grammar |
           | nlp_engine.py  |      | lexer.py +     |
           | Slot Filling   |      | parser.py      |
           +--------------+-+      +-+--------------+
                          |          |
                    Canonical DSL String
                              |
           +------------------v------------------+
           |   PHASE 1: LEXICAL ANALYSIS          |
           |   Deterministic Regex Scanner        |
           |   -> KEYWORD, IDENTIFIER, OPERATOR,  |
           |      NUMBER, STRING, COMMA tokens     |
           +------------------+------------------+
                              |
           +------------------v------------------+
           |   PHASE 2A: SYNTAX ANALYSIS          |
           |   Recursive Descent Parser           |
           |   -> Formal AST (QueryNode graph)    |
           +------------------+------------------+
                              |
           +------------------v------------------+
           |   PHASE 2B: NEURO-SYMBOLIC LAYER     |
           |   AI Intent + Entity Slot Filling    |
           |   -> Confidence Score + Entities     |
           +------------------+------------------+
                              |
           +------------------v------------------+
           |   PHASE 3: SEMANTIC ANALYSIS         |
           |   Symbol Table + Type Checking       |
           |   -> Schema-validated identifiers    |
           +------------------+------------------+
                              |
           +------------------v------------------+
           |   PHASE 4: IR OPTIMIZATION           |
           |   Predicate Pushdown + Merging       |
           |   -> Optimized AST                   |
           +------------------+------------------+
                              |
           +------------------v------------------+
           |   PHASE 5: CODE GENERATION           |
           |   Vectorized Pandas Emitter          |
           |   -> generated_extractor.py          |
           +------------------+------------------+
                              |
           +------------------v------------------+
           |   EXECUTION ENGINE (transpiler.py)   |
           |   + ML Anomaly Detection             |
           |   -> DataFrame + Analytics           |
           +-------------------------------------+
```

---

## 3. Compiler Pipeline -- Five Phases

### Phase 1: Lexical Analysis (`lexer.py`)

The **scanner** reads the canonical DSL string using ordered deterministic
regular expressions and produces a typed token stream.

**Token types recognized:**

| Token Type | Pattern | Example |
|---|---|---|
| `KEYWORD` | `GET`, `FROM`, `WHERE`, `AND`, `ORDER`, `BY`, `LIMIT`, `ASC`, `DESC`, `CONTAINS` | `GET` |
| `IDENTIFIER` | `[a-zA-Z_][a-zA-Z0-9_]*` | `merchant`, `amount` |
| `OPERATOR` | `>=`, `<=`, `!=`, `=`, `>`, `<` | `>`, `==` |
| `NUMBER` | `\d+(\.\d+)?` | `500`, `1450.00` |
| `STRING` | `'...'` or `"..."` | `'DEBIT'`, `'SBI'` |
| `COMMA` | `,` | `,` |

**Example tokenization:**

```
Input:  GET merchant, amount FROM transactions WHERE type = 'DEBIT' AND amount > 500

Output:
  KEYWORD    : GET
  IDENTIFIER : merchant
  COMMA      : ,
  IDENTIFIER : amount
  KEYWORD    : FROM
  IDENTIFIER : transactions
  KEYWORD    : WHERE
  IDENTIFIER : type
  OPERATOR   : =
  STRING     : 'DEBIT'
  KEYWORD    : AND
  IDENTIFIER : amount
  OPERATOR   : >
  NUMBER     : 500
```

---

### Phase 2A: Syntax Analysis & Abstract Syntax Tree (`parser.py`, `ast_nodes.py`)

A hand-written **recursive descent parser** (no external parser-generator
libraries) validates clause ordering against the formal grammar and constructs
a typed `QueryNode` AST graph.

**AST node types** (defined in `ast_nodes.py`):

| Node Class | Description |
|---|---|
| `QueryNode` | Root node -- holds projections, source, filter, order, limit |
| `IdentifierNode` | Column reference -- `merchant`, `amount`, `bank` |
| `BinaryOpNode` | Binary predicate -- `amount > 500`, `type == 'DEBIT'` |
| `LogicalOpNode` | Logical combinator -- `AND`, `OR` over conditions |
| `LiteralNode` | Constant -- Number (`500`) or String (`'DEBIT'`) |
| `OrderByNode` | Sorting directive -- field + `ASC`/`DESC` |

The workbench renders the AST as an **interactive Graphviz hierarchical tree
diagram** color-coded by node type:

- **Blue** -- `QueryNode` root
- **Slate** -- Structural clause nodes (`Projections`, `Source`, `LogicalOpNode`, `OrderByNode`)
- **Sky blue** -- `IdentifierNode` leaf values
- **Amber** -- `BinaryOpNode` operators
- **Green** -- `LiteralNode` constants (`NUMBER`, `STRING`)

---

### Phase 2B: Neuro-Symbolic Grammar Bridge (`ai_compiler.py`, `nlp_engine.py`)

Bridges **unstructured natural language** to **formal compiler grammar** without
requiring a large language model at runtime.

**Pipeline:**

1. **Intent Classification** -- Determines query intent (`TRANSACTION_QUERY`)
2. **Entity Slot Filling** -- Extracts typed entities: `type`, `bank`, `amount`, `category`
3. **AST Synthesis** -- `AICompilerAgent.synthesize_ast()` constructs a full `QueryNode` graph directly from entities
4. **DSL Emission** -- `nlp_engine.py` additionally emits a canonical DSL string for transparency

**Example:**

```
Input:   "Show my debit spends above 500 in SBI"

Extracted Entity Slots:
  type          -> DEBIT
  bank          -> SBI
  amount_filter -> > 500.0

Canonical DSL Output:
  GET merchant, amount, category, bank, txnTimestamp
  FROM transactions
  WHERE type = 'DEBIT' AND bank = 'SBI' AND amount > 500
  ORDER BY amount DESC
```

---

### Phase 3: Semantic Analysis & Symbol Table (`optimizer.py` -- `SemanticAnalyzer`)

Implements the **Visitor Pattern** (via `ASTVisitor` ABC) to traverse the AST
and validate all identifiers against the **Account Aggregator Schema Symbol Table**.

**Valid AA Schema:**

| Identifier | Type | Nullability |
|---|---|---|
| `amount` | FLOAT | NOT NULL |
| `merchant` | STRING | NULLABLE |
| `narration` | STRING | NULLABLE |
| `type` | STRING | NOT NULL |
| `bank` | STRING | NOT NULL |
| `category` | STRING | NULLABLE |
| `txnTimestamp` | DATETIME | NULLABLE |
| `mode` | STRING | NULLABLE |

**Checks performed:**
- **Identifier resolution** -- unknown column names raise `SemanticError`
- **Type consistency** -- numeric column (`FLOAT`) cannot be compared with `STRING` literal
- **Type coercion logging** -- records all `(identifier, schema_type, operand_type)` triples resolved during traversal

---

### Phase 4: Intermediate Representation (IR) Optimization (`optimizer.py` -- `ASTOptimizer`)

Performs **algebraic simplification** passes on the AST before target code emission:

#### Pass 1 -- Predicate Pushdown

Pushes all `WHERE` predicates into the streaming comprehension layer, eliminating
the need to load full transaction sets into memory before filtering.

#### Pass 2 -- Redundant Range Predicate Merging

Detects semantically equivalent overlapping bounds on the same column and merges
into the single strictest constraint:

```
Before:  WHERE amount > 200 AND amount > 500
After:   WHERE amount > 500
         [Optimization applied: merged weaker bound amount > 200]
```

#### Pass 3 -- Dead Column Pruning

Retains only requested projection attributes plus necessary reconciliation metadata keys.

#### Pass 4 -- Vectorized Branch-Free SIMD Engine

Generates NumPy/Pandas boolean mask expressions instead of per-row Python `if` branches.

---

### Phase 5: Target Code Generation (`generator.py`)

Emits a complete, self-contained Python script from the optimized blueprint
dictionary. The emitted script:

- Loads the AA JSON file safely with `encoding="utf-8"`
- Applies predicate-pushed list comprehension filtering
- Casts amounts to `float` defensively with `or 0.0` fallback
- Parses ISO-8601 timestamps via `pd.to_datetime(errors='coerce')`
- Computes Z-Score anomaly flags: `z = (x - mean) / stddev`, flags where `z > 1.5`
- Applies `ORDER BY` and `LIMIT` clauses

**Example emitted code:**

```python
import json
import pandas as pd
import numpy as np

with open("real_aa_data.json", "r", encoding="utf-8") as f:
    raw_payload = json.load(f)

tx_list = raw_payload.get("Account", {}).get("Transactions", {}).get("Transaction", [])

records = [
    {
        "merchant": tx.get("merchant"),
        "amount":   float(tx.get("amount") or 0.0),
    }
    for tx in tx_list
    if (str(tx.get("type") or "") == 'DEBIT') and
       (float(tx.get("amount") or 0.0) > 500)
]

df = pd.DataFrame(records)

# Z-Score Anomaly Detection
if not df.empty and "amount" in df.columns:
    mean_val = df["amount"].mean()
    std_val  = df["amount"].std(ddof=0) or 1.0
    df["z_score"]    = ((df["amount"] - mean_val) / std_val).round(2)
    df["is_anomaly"] = df["z_score"] > 1.5
```

---

## 4. Grammar Specification (BNF)

```bnf
<query>      ::= "GET" <field-list> "FROM" <source> [ <where> ] [ <order> ] [ <limit> ]

<field-list> ::= <identifier> { "," <identifier> }

<source>     ::= <identifier>

<where>      ::= "WHERE" <condition> { "AND" <condition> }

<condition>  ::= <identifier> <operator> <literal>
               | <identifier> "CONTAINS" <string-literal>

<operator>   ::= "=" | "!=" | ">" | ">=" | "<" | "<="

<literal>    ::= <number-literal> | <string-literal>

<order>      ::= "ORDER" "BY" <identifier> [ "ASC" | "DESC" ]

<limit>      ::= "LIMIT" <number-literal>

<identifier>     ::= [a-zA-Z_][a-zA-Z0-9_]*
<number-literal> ::= \d+(\.\d+)?
<string-literal> ::= "'" [^']* "'" | '"' [^"]* '"'
```

---

## 5. AST Node Hierarchy

```
ASTNode (ABC)
|-- QueryNode              <- Root: GET ... FROM ... WHERE ... ORDER BY ... LIMIT
|   |-- projections : List[IdentifierNode]
|   |-- source      : IdentifierNode
|   |-- filter_clause : LogicalOpNode | None
|   |-- order_clause  : OrderByNode | None
|   +-- limit_val     : int | None
|
|-- IdentifierNode         <- Column reference (merchant, amount, bank)
|
|-- LiteralNode            <- Constant value
|   |-- value     : Any
|   +-- data_type : "NUMBER" | "STRING"
|
|-- BinaryOpNode           <- Predicate operator
|   |-- left  : IdentifierNode
|   |-- op    : str  (==, >, <, >=, <=, !=, CONTAINS)
|   +-- right : LiteralNode
|
|-- LogicalOpNode          <- Logical combinator
|   |-- op         : "AND" | "OR"
|   +-- conditions : List[ASTNode]
|
+-- OrderByNode            <- Sorting directive
    |-- field     : IdentifierNode
    +-- direction : "ASC" | "DESC"
```

The `ASTVisitor` abstract base class implements the **Visitor Pattern**,
decoupling tree traversal logic (`SemanticAnalyzer`, `ASTOptimizer`) from the
node hierarchy. A new analysis pass requires only a new Visitor subclass.

---

## 6. Project Structure

```
aa_transpiler/
|
|-- app.py                       Streamlit Compiler Workbench & Analytics Dashboard
|
|-- Compiler Pipeline
|   |-- lexer.py                 Phase 1: Deterministic regex scanner
|   |-- parser.py                Phase 2A: Recursive descent parser + blueprint
|   |-- ast_nodes.py             AST node hierarchy + ASTVisitor ABC
|   |-- optimizer.py             Phase 3: SemanticAnalyzer + Phase 4: ASTOptimizer
|   +-- generator.py             Phase 5: Vectorized Pandas code emitter
|
|-- AI Layer
|   |-- ai_compiler.py           Neuro-symbolic AST synthesizer
|   +-- nlp_engine.py            Natural language -> canonical DSL translator
|
|-- Execution & Analytics
|   |-- transpiler.py            In-memory execution engine + anomaly detection
|   |-- analytics.py             Portfolio expense analytics (11 functions)
|   |-- categorizer.py           Merchant -> spend category classifier
|   +-- reconciliation.py        Self-transfer detection (SBI <-> IOB)
|
|-- Data
|   |-- aggregate_banks.py       Multi-bank CSV -> AA JSON normalizer
|   |-- real_aa_data.json        814-transaction live banking dataset
|   |-- sample_aa.json           6-transaction mock dataset (fallback)
|   |-- sbi_statement.csv        Raw SBI bank export
|   +-- iob_statement.csv        Raw IOB bank export
|
|-- Config
|   |-- .streamlit/
|   |   +-- config.toml          Dark mode base theme + accent colors
|   |-- requirements.txt         Python dependencies
|   +-- pyrightconfig.json       Type checker configuration
|
+-- Generated
    |-- generated_extractor.py   Latest emitted target code
    +-- input.txt                Sample DSL query input
```

---

## 7. Setup & Running

### Prerequisites

- Python 3.11 or higher
- pip

### Installation

```bash
# Clone the repository
git clone <repo-url>
cd aa_transpiler

# Install dependencies
pip install -r requirements.txt
```

**`requirements.txt`:**

```
streamlit
pandas
plotly
scikit-learn
numpy
```

### Running the Workbench

```bash
streamlit run app.py
```

The application opens at `http://localhost:8501`.

**Demo credentials:**

| Field | Value |
|---|---|
| Username | `admin` |
| Password | `fintranspile2026` |

Or click **Instant Demo Access** to bypass authentication.

### Running the Compiler Pipeline Standalone

```python
from transpiler import query_aa
import json

with open("real_aa_data.json", "r", encoding="utf-8") as f:
    payload = json.load(f)

# Using Direct Grammar DSL
df = query_aa(
    "GET merchant, amount, bank FROM transactions "
    "WHERE type = 'DEBIT' AND amount > 1000 ORDER BY amount DESC",
    payload
)
print(df.head(10))

# Using Natural Language
from nlp_engine import natural_language_to_query
dsl = natural_language_to_query("Show highest SBI debits above 1000")
df = query_aa(dsl, payload)
print(df)
```

### Regenerating the AA JSON from Bank Statements

```bash
python aggregate_banks.py
```

Reads `sbi_statement.csv` and `iob_statement.csv`, normalizes merchant names,
parses UPI narrations, and writes the merged `real_aa_data.json`.

---

## 8. Query Examples

### Direct Grammar DSL

```sql
-- All debit transactions above Rs. 500
GET merchant, amount, bank, txnTimestamp
FROM transactions
WHERE type = 'DEBIT' AND amount > 500
ORDER BY amount DESC

-- SBI outflows only
GET merchant, amount, category
FROM transactions
WHERE type = 'DEBIT' AND bank = 'SBI'

-- Food and Dining category
GET merchant, amount, txnTimestamp
FROM transactions
WHERE category CONTAINS 'Food'
ORDER BY amount DESC
LIMIT 20

-- Optimizer demo: redundant predicate merging
-- The optimizer detects amount > 200 is subsumed by amount > 500 and prunes it
GET merchant, amount, bank
FROM transactions
WHERE type = 'DEBIT' AND amount > 200 AND amount > 500
```

### Natural Language Queries

```
Show my debit spends above 200 in SBI
Show all IOB debits
Show highest 10 spends
Show education fees
Show food spends in IOB
Show received credits above 10000
```

---

## 9. Data Pipeline

### Multi-Bank Normalization (`aggregate_banks.py`)

Real-world CSV bank statements are non-uniform:

| Bank | Amount Column | Date Format | Merchant Info |
|---|---|---|---|
| SBI | `Withdrawal Amt.` / `Deposit Amt.` | `DD/MM/YYYY` | UPI narration string |
| IOB | `Debit` / `Credit` | `DD-MM-YYYY` | Description field |

Both are normalized into the RBI Account Aggregator JSON schema:

```json
{
  "Account": {
    "Transactions": {
      "Transaction": [
        {
          "txnId": "TXN_SBI_0001",
          "type": "DEBIT",
          "amount": "1450.00",
          "bank": "SBI",
          "narration": "UPI/9876543210/Tea shop/YESB0001234",
          "merchant": "Tea shop",
          "txnTimestamp": "2024-01-15T10:30:00+05:30",
          "mode": "UPI",
          "category": "Food & Dining"
        }
      ]
    }
  }
}
```

### Anomaly Detection (Dual Engine)

| Engine | Method | Threshold |
|---|---|---|
| **Statistical** | Z-Score: `z = (x - mean) / stddev` | `z > 1.5` |
| **ML** | Scikit-Learn Isolation Forest | `contamination = 0.08` |

Transactions flagged by both engines are shown in the **High Severity Outlier Alert** panel.

---

## 10. Design Decisions

### Why no PLY / ANTLR / YACC?

The compiler is intentionally hand-crafted using Python's standard library `re`
module to demonstrate first-principles understanding of lexical scanning and
recursive descent parsing -- the core learning objective of the university
compiler design course.

### Why Graphviz DOT for AST Visualization?

`st.graphviz_chart()` renders DOT notation using the browser-side dagre-d3
engine without requiring a system-level Graphviz binary, making it portable
across academic demonstration environments.

### Why dual input modes (DSL + NLP)?

The direct grammar DSL demonstrates formal compiler theory end-to-end. The NLP
mode demonstrates practical relevance -- a financial auditor cannot be expected
to write SQL-like syntax, so the neuro-symbolic layer bridges the gap without
introducing LLM API dependencies.

### Why Visitor Pattern for Semantic Analysis?

The Visitor Pattern cleanly separates tree traversal logic (`SemanticAnalyzer`,
`ASTOptimizer`) from node data structures (`ast_nodes.py`). A new analysis
pass requires only a new Visitor subclass -- no modifications to any existing
node hierarchy.

### Why Obsidian Dark Mode as default?

The `.streamlit/config.toml` defaults to `base = "dark"` to ensure Streamlit's
internal React components (segmented controls, dataframes, charts) correctly
inherit dark backgrounds. The CSS token system (`--bg-main: #0A0D14`) overrides
remaining Streamlit defaults for a consistent Obsidian + Cupertino Glass aesthetic.

---

*FinTranspile Studio -- Compiler Workbench v3.2 | University Academic Specification*