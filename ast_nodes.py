"""
Formal Abstract Syntax Tree (AST) Node Hierarchy & Visitor Pattern
Compliant with standard Compiler Design specifications.
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Any


class ASTNode(ABC):
    """Abstract Base Class for all AST Nodes."""
    @abstractmethod
    def accept(self, visitor: 'ASTVisitor') -> Any:
        pass


class LiteralNode(ASTNode):
    """Represents constant literals (Number, String)."""
    def __init__(self, value: Any, data_type: str):
        self.value = value
        self.data_type = data_type  # 'NUMBER', 'STRING'

    def accept(self, visitor: 'ASTVisitor'):
        return visitor.visit_literal(self)


class IdentifierNode(ASTNode):
    """Represents variable or column identifiers (amount, merchant, bank)."""
    def __init__(self, name: str):
        self.name = name

    def accept(self, visitor: 'ASTVisitor'):
        return visitor.visit_identifier(self)


class BinaryOpNode(ASTNode):
    """Represents binary operations (e.g. amount > 500, type == 'DEBIT')."""
    def __init__(self, left: IdentifierNode, op: str, right: LiteralNode):
        self.left = left
        self.op = op
        self.right = right

    def accept(self, visitor: 'ASTVisitor'):
        return visitor.visit_binary_op(self)


class LogicalOpNode(ASTNode):
    """Represents logical chaining (AND / OR)."""
    def __init__(self, op: str, conditions: List[ASTNode]):
        self.op = op
        self.conditions = conditions

    def accept(self, visitor: 'ASTVisitor'):
        return visitor.visit_logical_op(self)


class OrderByNode(ASTNode):
    """Represents ORDER BY clauses."""
    def __init__(self, field: IdentifierNode, direction: str = "ASC"):
        self.field = field
        self.direction = direction

    def accept(self, visitor: 'ASTVisitor'):
        return visitor.visit_order_by(self)


class QueryNode(ASTNode):
    """Root node representing the complete parsed Query."""
    def __init__(
        self,
        projections: List[IdentifierNode],
        source: IdentifierNode,
        filter_clause: Optional[LogicalOpNode] = None,
        order_clause: Optional[OrderByNode] = None,
        limit_val: Optional[int] = None
    ):
        self.projections = projections
        self.source = source
        self.filter_clause = filter_clause
        self.order_clause = order_clause
        self.limit_val = limit_val

    def accept(self, visitor: 'ASTVisitor'):
        return visitor.visit_query(self)


# ==========================================
# VISITOR PATTERN INTERFACE
# ==========================================
class ASTVisitor(ABC):
    @abstractmethod
    def visit_literal(self, node: LiteralNode): pass
    @abstractmethod
    def visit_identifier(self, node: IdentifierNode): pass
    @abstractmethod
    def visit_binary_op(self, node: BinaryOpNode): pass
    @abstractmethod
    def visit_logical_op(self, node: LogicalOpNode): pass
    @abstractmethod
    def visit_order_by(self, node: OrderByNode): pass
    @abstractmethod
    def visit_query(self, node: QueryNode): pass