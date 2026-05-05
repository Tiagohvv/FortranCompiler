from astree import *
from context import Context, ScopeKind, SymbolKind, FortranType, make_variable, make_array
from typing import List, Dict
import os
from utils_loader import load_utilities

class Translator:
    def __init__(self):
        self.context = Context()
        self.code = []
        self.symbol_offsets = {}  # Map symbol name to its index in global memory
        self.next_offset = 0
        self.utils_path = os.path.join(os.path.dirname(__file__), "..", "utils")

    def translate(self, node: ASTNode) -> str:
        self.code = []
        self.visit(node)
        # Main programs should end with STOP before support functions
        self.code.append("STOP")
        return self.get_full_code()

    def visit(self, node: ASTNode):
        if node is None:
            return
        
        method_name = f"visit_{type(node).__name__}"
        visitor = getattr(self, method_name, self.generic_visit)
        return visitor(node)

    def generic_visit(self, node: ASTNode):
        # Default behavior: visit all children if possible
        for attr in vars(node).values():
            if isinstance(attr, ASTNode):
                self.visit(attr)
            elif isinstance(attr, list):
                for item in attr:
                    if isinstance(item, ASTNode):
                        self.visit(item)

    def visit_ProgramNode(self, node: ProgramNode):
        for unit in node.units:
            self.visit(unit)

    def visit_MainProgramNode(self, node: MainProgramNode):
        # Enter program scope
        self.context.enter_scope(node.name or "MAIN", ScopeKind.PROGRAM)
        
        if node.body:
            self.visit(node.body)
        
        for sub in node.internal_subprograms:
            self.visit(sub)
            
        self.context.exit_scope()

    def visit_BodyNode(self, node: BodyNode):
        for construct in node.constructs:
            self.visit(construct)

    def visit_TypeDeclarationNode(self, node: TypeDeclarationNode):
        fort_type = FortranType.from_str(node.type_spec.name)
        
        for entity in node.entities:
            size = 1
            if entity.array_spec:
                # Simplified array size calculation (assumes integer literals for now)
                # In a real Fortran compiler, this could be a constant expression
                if isinstance(entity.array_spec, list):
                    for spec in entity.array_spec:
                        if isinstance(spec, ExplicitShapeSpecNode):
                            # Assuming spec.upper is an IntLiteralNode
                            # This is a simplification
                            size *= self.evaluate_constant(spec.upper)
                            if spec.lower:
                                # handle lower bound if needed
                                pass
                elif isinstance(entity.array_spec, ExplicitShapeSpecNode):
                    size = self.evaluate_constant(entity.array_spec.upper)

            # Register in context
            sym = make_variable(entity.name, fort_type) if size == 1 else make_array(entity.name, fort_type, [])
            
            if self.context.declare(sym):
                offset = self.next_offset
                self.symbol_offsets[sym.name.upper()] = offset
                self.next_offset += size
                
                # No standard F77 initialization in declarations
            else:
                pass

    def evaluate_constant(self, node: ASTNode) -> int:
        """Helper to evaluate constant expressions during declaration."""
        if isinstance(node, IntLiteralNode):
            return node.value
        # Add more constant folding if needed
        return 1

    def visit_IntLiteralNode(self, node: IntLiteralNode):
        self.code.append(f"PUSHI {node.value}")

    def visit_RealLiteralNode(self, node: RealLiteralNode):
        # Assuming VM supports floats with PUSHF or similar
        self.code.append(f"PUSHF {node.value}")

    def visit_StringLiteralNode(self, node: StringLiteralNode):
        self.code.append(f'PUSHS "{node.value}"')

    def visit_VariableNode(self, node: VariableNode):
        name = node.name.upper()
        if name in self.symbol_offsets:
            offset = self.symbol_offsets[name]
            self.code.append(f"PUSHG {offset}")
        else:
            # Semantic error: undefined variable
            self.context.error(f"Undefined variable: {node.name}")

    def visit_AssignmentNode(self, node: AssignmentNode):
        # 1. Evaluate the expression (right hand side)
        self.visit(node.value)
        
        # 2. Get the offset of the variable
        name = node.name.upper()
        if name in self.symbol_offsets:
            offset = self.symbol_offsets[name]
            # 3. Store the value
            # TODO: Handle array subscripts
            self.code.append(f"STOREG {offset}")
        else:
            self.context.error(f"Undefined variable: {node.name}")

    def visit_BinaryOpNode(self, node: BinaryOpNode):
        self.visit(node.left)
        self.visit(node.right)
        
        if node.op == '**':
            # Call our support function pow
            self.code.append("PUSHA pow")
            self.code.append("CALL")
            # After call, result is in fp[-2] slot, fp[-1] is still on top
            # We pop the original exponent to reveal the result
            self.code.append("POP 1")
            return

        mapping = {
            '+': 'ADD',
            '-': 'SUB',
            '*': 'MUL',
            '/': 'DIV'
        }
        
        op = mapping.get(node.op)
        if op:
            self.code.append(op)
        else:
            self.context.error(f"Unsupported binary operator: {node.op}")

    def visit_UnaryOpNode(self, node: UnaryOpNode):
        self.visit(node.operand)
        if node.op == '-':
            # Minus: push -1 and multiply
            self.code.append("PUSHI -1")
            self.code.append("MUL")
        elif node.op == '+':
            # Plus does nothing
            pass
        elif node.op == 'NOT':
            self.code.append("NOT")

    def visit_PrintStmtNode(self, node: PrintStmtNode):
        for i, item in enumerate(node.items):
            # Evaluate the expression
            self.visit(item)
            
            # Determine type and emit the correct WRITE instruction
            expr_type = self.infer_type(item)
            if expr_type == FortranType.REAL:
                self.code.append("WRITEF")
            elif expr_type == FortranType.CHARACTER:
                self.code.append("WRITES")
            else:
                # Default to integer
                self.code.append("WRITEI")
        
        # New line at the end of PRINT
        self.code.append("WRITELN")

    def infer_type(self, node: ASTNode) -> FortranType:
        """Simple type inference helper."""
        if isinstance(node, IntLiteralNode):
            return FortranType.INTEGER
        if isinstance(node, RealLiteralNode):
            return FortranType.REAL
        if isinstance(node, StringLiteralNode):
            return FortranType.CHARACTER
        if isinstance(node, VariableNode):
            sym = self.context.lookup(node.name)
            if sym:
                return sym.fort_type
        if isinstance(node, BinaryOpNode):
            # For now, base it on the left operand
            return self.infer_type(node.left)
        return FortranType.INTEGER

    def get_allocation_code(self) -> List[str]:
        """Returns the PUSHI 0 instructions for all declared variable slots."""
        return ["PUSHI 0"] * self.next_offset

    def get_full_code(self) -> str:
        """Combines allocation, START, execution code, and utilities."""
        allocations = self.get_allocation_code()
        # START now comes AFTER global allocations
        start_block = ["START"]
        support_functions = load_utilities(self.utils_path)
        
        return "\n".join(allocations + start_block + self.code + support_functions)

