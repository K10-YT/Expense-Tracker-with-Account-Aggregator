"""
Semantic Analysis (Symbol Table Type-Checking) & AST Optimization Passes.
- Constant Folding
- Predicate Simplification (e.g. amount > 100 AND amount > 500 => amount > 500)
- Dead Code / Redundant Filter Elimination
"""

from ast_nodes import ASTVisitor, QueryNode, BinaryOpNode, LogicalOpNode, LiteralNode, IdentifierNode
from typing import Dict, List, Tuple


# ==========================================
# 1. SEMANTIC ANALYZER & SYMBOL TABLE
# ==========================================
VALID_AA_SCHEMA = {
    "amount": "FLOAT",
    "merchant": "STRING",
    "narration": "STRING",
    "type": "STRING",
    "bank": "STRING",
    "category": "STRING",
    "txnTimestamp": "DATETIME",
    "mode": "STRING"
}

class SemanticAnalyzer(ASTVisitor):
    def __init__(self):
        self.symbol_table: Dict[str, str] = VALID_AA_SCHEMA
        self.semantic_errors: List[str] = []
        self.type_resolutions: List[Tuple[str, str, str]] = []

    def visit_query(self, node: QueryNode):
        # Validate projection identifiers
        for proj in node.projections:
            proj.accept(self)
        if node.filter_clause:
            node.filter_clause.accept(self)

    # pyrefly: ignore[bad-override]
    def visit_identifier(self, node: IdentifierNode):
        if node.name not in self.symbol_table:
            self.semantic_errors.append(f"Semantic Error: Identifier '{node.name}' not found in Account Aggregator schema.")
        return self.symbol_table.get(node.name, "UNKNOWN")

    # pyrefly: ignore[bad-override]
    def visit_literal(self, node: LiteralNode):
        return node.data_type

    def visit_binary_op(self, node: BinaryOpNode):
        ident_type = node.left.accept(self)
        lit_type = node.right.accept(self)

        # Type Coercion / Validation check
        if ident_type == "FLOAT" and lit_type != "NUMBER":
            self.semantic_errors.append(f"Type Error: Cannot compare numeric column '{node.left.name}' with string literal '{node.right.value}'.")
        # pyrefly: ignore[bad-argument-type]
        self.type_resolutions.append((node.left.name, ident_type, lit_type))

    def visit_logical_op(self, node: LogicalOpNode):
        for cond in node.conditions:
            cond.accept(self)

    def visit_order_by(self, node): pass


# ==========================================
# 2. AST OPTIMIZER PASS (Predicate Pushdown & Simplification)
# ==========================================
class ASTOptimizer:
    """
    Performs compiler optimization passes on the AST:
    - Merges redundant range predicates on the same numeric column
      e.g., (amount > 200 AND amount > 500) -> (amount > 500)
    """
    @staticmethod
    def optimize(query_node: QueryNode) -> Tuple[QueryNode, List[str]]:
        optimizations_applied = []
        if not query_node.filter_clause or not query_node.filter_clause.conditions:
            return query_node, optimizations_applied

        gt_thresholds = {}
        lt_thresholds = {}
        remaining_conditions = []

        for cond in query_node.filter_clause.conditions:
            if isinstance(cond, BinaryOpNode) and cond.right.data_type == "NUMBER":
                col = cond.left.name
                val = float(cond.right.value)
                op = cond.op

                if op in (">", ">="):
                    if col not in gt_thresholds:
                        gt_thresholds[col] = (op, val, cond)
                    else:
                        prev_op, prev_val, _ = gt_thresholds[col]
                        # Keep the stricter bound
                        if val > prev_val:
                            optimizations_applied.append(f"Simplified redundant predicate on '{col}': merged {col} {prev_op} {prev_val} into {col} {op} {val}")
                            gt_thresholds[col] = (op, val, cond)
                        else:
                            optimizations_applied.append(f"Pruned weaker bound: kept {col} {prev_op} {prev_val}")
                elif op in ("<", "<="):
                    if col not in lt_thresholds:
                        lt_thresholds[col] = (op, val, cond)
                    else:
                        prev_op, prev_val, _ = lt_thresholds[col]
                        if val < prev_val:
                            optimizations_applied.append(f"Simplified redundant predicate on '{col}': merged {col} {prev_op} {prev_val} into {col} {op} {val}")
                            lt_thresholds[col] = (op, val, cond)
                        else:
                            optimizations_applied.append(f"Pruned weaker bound: kept {col} {prev_op} {prev_val}")
                else:
                    remaining_conditions.append(cond)
            else:
                remaining_conditions.append(cond)

        for _, (_, _, node) in gt_thresholds.items():
            remaining_conditions.append(node)
        for _, (_, _, node) in lt_thresholds.items():
            remaining_conditions.append(node)

        query_node.filter_clause.conditions = remaining_conditions
        return query_node, optimizations_applied