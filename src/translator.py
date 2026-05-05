from astree import *
from context import Context, ScopeKind, SymbolKind, FortranType, make_variable, make_array
from typing import List, Dict
import os
from utils_loader import load_utilities

class Translator:
    def __init__(self):
        self.context = Context()
        self.code = []
        self.symbol_offsets = {}  # Map symbol name to its index in memory
        self.global_offsets = {}  # Backup for global offsets when in subprogram
        self.next_offset = 0
        self.save_global_next = 0
        self.in_subprogram = False
        self.utils_path = os.path.join(os.path.dirname(__file__), "..", "utils")
        self.label_count = 0

    def get_unique_label(self, prefix: str) -> str:
        self.label_count += 1
        return f"{prefix}{self.label_count}"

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
                
                # In subprograms, we need to allocate space on the stack for locals
                if self.in_subprogram:
                    for _ in range(size):
                        self.code.append("PUSHI 0")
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
            if self.in_subprogram:
                self.code.append(f"PUSHL {offset}")
            else:
                self.code.append(f"PUSHG {offset}")
        else:
            self.context.error(f"Undefined variable: {node.name}")

    def visit_ArrayAccessNode(self, node: ArrayAccessNode):
        # Calculate the address
        self.emit_address_calculation(node.name, node.subscripts)
        # Load the value from that address
        self.code.append("LOAD 0")

    def emit_address_calculation(self, name, subscripts):
        offset = self.symbol_offsets.get(name.upper())
        if offset is None:
            self.context.error(f"Undefined array: {name}")
            return
            
        # Base address
        if self.in_subprogram:
            self.code.append("PUSHFP")
        else:
            self.code.append("PUSHGP")
            
        self.code.append(f"PUSHI {offset}")
        self.code.append("PADD")
        
        # 1D for now: base + (index - 1)
        if subscripts:
            sub = subscripts[0]
            self.visit(sub.index)
            self.code.append("PUSHI 1")
            self.code.append("SUB")
            self.code.append("PADD")

    def visit_AssignmentNode(self, node: AssignmentNode):
        if node.subscripts:
            # Array assignment: EWVM STORE expects [address, value]
            # Calculate the address (a)
            self.emit_address_calculation(node.name, node.subscripts)
            # Calculate the value (v)
            self.visit(node.value)
            # Store v in a[0]
            self.code.append("STORE 0")
        else:
            # Scalar assignment
            self.visit(node.value)
            name = node.name.upper()
            if name in self.symbol_offsets:
                offset = self.symbol_offsets[name]
                if self.in_subprogram:
                    self.code.append(f"STOREL {offset}")
                else:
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

    def visit_ReadStmtNode(self, node: ReadStmtNode):
        for item in node.items:
            # Read string from keyboard
            self.code.append("READ")
            
            # Lookup variable to know its type
            name = item.name.upper()
            sym = self.context.lookup(name)
            if not sym:
                self.context.error(f"Undefined variable in READ: {item.name}")
                continue
            
            # Convert string to appropriate type
            if sym.fort_type == FortranType.INTEGER:
                self.code.append("ATOI")
            elif sym.fort_type == FortranType.REAL:
                self.code.append("ATOF")
            
            # Store in memory
            if name in self.symbol_offsets:
                if item.subscripts:
                    # EWVM STORE expects [address, value]
                    # Calculate address
                    self.emit_address_calculation(item.name, item.subscripts)
                    # Swap so address is below the value from READ+ATOI
                    self.code.append("SWAP")
                    self.code.append("STORE 0")
                else:
                    offset = self.symbol_offsets[name]
                    if self.in_subprogram:
                        self.code.append(f"STOREL {offset}")
                    else:
                        self.code.append(f"STOREG {offset}")
            else:
                self.context.error(f"Offset not found for variable: {item.name}")

    def visit_SubscriptNode(self, node: SubscriptNode):
        self.visit(node.index)

    def visit_LabelDoNode(self, node: LabelDoNode):
        # DO label var = start, stop, step
        if isinstance(node.loop_control, IterLoopControlNode):
            ctrl = node.loop_control
            # Initialize variable
            self.visit(ctrl.start)
            name = ctrl.var.upper()
            offset = self.symbol_offsets.get(name)
            if self.in_subprogram:
                self.code.append(f"STOREL {offset}")
            else:
                self.code.append(f"STOREG {offset}")
            
            # Labels
            start_label = self.get_unique_label("loopstart")
            end_label = self.get_unique_label("loopend")
            
            self.code.append(f"{start_label}:")
            
            # Check condition (I <= stop)
            if self.in_subprogram:
                self.code.append(f"PUSHL {offset}")
            else:
                self.code.append(f"PUSHG {offset}")
            self.visit(ctrl.stop)
            self.code.append("INFEQ")
            self.code.append(f"JZ {end_label}")
            
            # Visit body
            self.visit(node.body)
            # handle end_action if any
            if node.end_action:
                self.visit(node.end_action)
            
            # Increment
            if self.in_subprogram:
                self.code.append(f"PUSHL {offset}")
            else:
                self.code.append(f"PUSHG {offset}")
                
            if ctrl.step:
                self.visit(ctrl.step)
            else:
                self.code.append("PUSHI 1")
            self.code.append("ADD")
            
            if self.in_subprogram:
                self.code.append(f"STOREL {offset}")
            else:
                self.code.append(f"STOREG {offset}")
            
            # Jump back
            self.code.append(f"JUMP {start_label}")
            self.code.append(f"{end_label}:")

    def visit_BlockDoNode(self, node: BlockDoNode):
        # DO ... ENDDO
        if isinstance(node.loop_control, IterLoopControlNode):
            ctrl = node.loop_control
            self.visit(ctrl.start)
            name = ctrl.var.upper()
            offset = self.symbol_offsets.get(name)
            if self.in_subprogram:
                self.code.append(f"STOREL {offset}")
            else:
                self.code.append(f"STOREG {offset}")
            
            start_label = self.get_unique_label("dostart")
            end_label = self.get_unique_label("doend")
            
            self.code.append(f"{start_label}:")
            if self.in_subprogram:
                self.code.append(f"PUSHL {offset}")
            else:
                self.code.append(f"PUSHG {offset}")
            self.visit(ctrl.stop)
            self.code.append("INFEQ")
            self.code.append(f"JZ {end_label}")
            
            self.visit(node.body)
            
            if self.in_subprogram:
                self.code.append(f"PUSHL {offset}")
            else:
                self.code.append(f"PUSHG {offset}")
                
            if ctrl.step:
                self.visit(ctrl.step)
            else:
                self.code.append("PUSHI 1")
            self.code.append("ADD")
            
            if self.in_subprogram:
                self.code.append(f"STOREL {offset}")
            else:
                self.code.append(f"STOREG {offset}")
            
            self.code.append(f"JUMP {start_label}")
            self.code.append(f"{end_label}:")

    def visit_FunctionNode(self, node: FunctionNode):
        # Start subprogram mode
        old_offsets = self.symbol_offsets
        old_next = self.next_offset
        self.symbol_offsets = {}
        self.next_offset = 0
        self.in_subprogram = True
        
        # Enter Scope
        self.context.enter_scope(node.name, ScopeKind.FUNCTION)
        
        # Label
        self.code.append(f"\n// --- Function {node.name} ---")
        self.code.append(f"{node.name.lower()}:")
        
        # Parameters (negative offsets)
        num_params = len(node.params)
        for i, param in enumerate(node.params):
            # fp[-1] is last param, fp[-2] second last...
            offset = i - num_params
            self.symbol_offsets[param.upper()] = offset
            # Register in context scope
            self.context.declare(make_variable(param, FortranType.INTEGER))
            
        # Result variable maps to first param slot
        self.symbol_offsets[node.name.upper()] = -num_params
        
        # Body
        if node.body:
            self.visit(node.body)
            
        # Default return (only if not already returned)
        if not self.code or self.code[-1] != "RETURN":
            if self.next_offset > 0:
                self.code.append(f"POP {self.next_offset}")
            self.code.append("RETURN")
        
        # Restore global state
        self.context.exit_scope()
        self.symbol_offsets = old_offsets
        self.next_offset = old_next
        self.in_subprogram = False

    def visit_ReturnNode(self, node: ReturnNode):
        # Clean up locals before returning
        if self.next_offset > 0:
            self.code.append(f"POP {self.next_offset}")
        self.code.append("RETURN")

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

