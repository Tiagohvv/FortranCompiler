import re
from astree import ASTNode, IntLiteralNode, RealLiteralNode, BinaryOpNode, UnaryOpNode, LogicalLiteralNode

def fold_constants(node: ASTNode) -> ASTNode:
    if isinstance(node, BinaryOpNode):
        node.left = fold_constants(node.left)
        node.right = fold_constants(node.right)
        
        # INTEGER constant folding
        if isinstance(node.left, IntLiteralNode) and isinstance(node.right, IntLiteralNode):
            v1, v2 = node.left.value, node.right.value
            if node.op == '+': return IntLiteralNode(v1 + v2)
            if node.op == '-': return IntLiteralNode(v1 - v2)
            if node.op == '*': return IntLiteralNode(v1 * v2)
            if node.op == '/' and v2 != 0: return IntLiteralNode(v1 // v2)
            if node.op == '**': return IntLiteralNode(v1 ** v2)
            
        # REAL constant folding
        if (isinstance(node.left, (IntLiteralNode, RealLiteralNode)) and 
            isinstance(node.right, (IntLiteralNode, RealLiteralNode)) and
            (isinstance(node.left, RealLiteralNode) or isinstance(node.right, RealLiteralNode))):
            v1 = float(node.left.value)
            v2 = float(node.right.value)
            if node.op == '+': return RealLiteralNode(v1 + v2)
            if node.op == '-': return RealLiteralNode(v1 - v2)
            if node.op == '*': return RealLiteralNode(v1 * v2)
            if node.op == '/' and v2 != 0: return RealLiteralNode(v1 / v2)
            
    elif isinstance(node, UnaryOpNode):
        node.operand = fold_constants(node.operand)
        if isinstance(node.operand, IntLiteralNode):
            if node.op == '-': return IntLiteralNode(-node.operand.value)
            if node.op == '+': return node.operand
        elif isinstance(node.operand, RealLiteralNode):
            if node.op == '-': return RealLiteralNode(-node.operand.value)
            if node.op == '+': return node.operand
            
    for attr_name, attr_value in vars(node).items():
        if isinstance(attr_value, ASTNode):
            setattr(node, attr_name, fold_constants(attr_value))
        elif isinstance(attr_value, list):
            new_list = []
            for item in attr_value:
                if isinstance(item, ASTNode):
                    new_list.append(fold_constants(item))
                else:
                    new_list.append(item)
            setattr(node, attr_name, new_list)
            
    return node

def optimize_vm_code(code: str) -> str:
    lines = [line.strip() for line in code.splitlines() if line.strip()]
    
    changed = True
    while changed:
        changed = False
        new_lines = []
        i = 0
        while i < len(lines):
            # PUSHI v1, [ADD|SUB], PUSHI v2, [ADD|SUB]
            if i + 3 < len(lines):
                l1 = lines[i]
                l2 = lines[i+1]
                l3 = lines[i+2]
                l4 = lines[i+3]
                
                m1 = re.match(r"^PUSHI\s+(-?\d+)$", l1)
                m3 = re.match(r"^PUSHI\s+(-?\d+)$", l3)
                
                if m1 and m3 and l2 in ("ADD", "SUB", "MUL", "DIV") and l4 in ("ADD", "SUB", "MUL", "DIV"):
                    v1 = int(m1.group(1))
                    v2 = int(m3.group(1))
                    
                    # Consecutive additions/subtractions
                    if l2 in ("ADD", "SUB") and l4 in ("ADD", "SUB"):
                        delta1 = v1 if l2 == "ADD" else -v1
                        delta2 = v2 if l4 == "ADD" else -v2
                        total_delta = delta1 + delta2
                        
                        if total_delta == 0:
                            changed = True
                            i += 4
                            continue
                        else:
                            new_op = "ADD" if total_delta > 0 else "SUB"
                            new_val = abs(total_delta)
                            new_lines.append(f"PUSHI {new_val}")
                            new_lines.append(new_op)
                            changed = True
                            i += 4
                            continue
                    
                    # Consecutive multiplications
                    if l2 == "MUL" and l4 == "MUL":
                        new_val = v1 * v2
                        new_lines.append(f"PUSHI {new_val}")
                        new_lines.append("MUL")
                        changed = True
                        i += 4
                        continue
                    
                    # Consecutive divisions
                    if l2 == "DIV" and l4 == "DIV":
                        new_val = v1 * v2
                        new_lines.append(f"PUSHI {new_val}")
                        new_lines.append("DIV")
                        changed = True
                        i += 4
                        continue
            
            # Identity operations
            if i + 1 < len(lines):
                l1 = lines[i]
                l2 = lines[i+1]
                m1 = re.match(r"^PUSHI\s+(-?\d+)$", l1)
                if m1:
                    v = int(m1.group(1))
                    if (v == 0 and l2 in ("ADD", "SUB")) or (v == 1 and l2 in ("MUL", "DIV")):
                        changed = True
                        i += 2
                        continue
                    if v == 0 and l2 == "MUL":
                        pass

            # PUSHI x, PUSHI y, [ADD|SUB|MUL|DIV] -> PUSHI result
            if i + 2 < len(lines):
                l1 = lines[i]
                l2 = lines[i+1]
                l3 = lines[i+2]
                
                m1 = re.match(r"^PUSHI\s+(-?\d+)$", l1)
                m2 = re.match(r"^PUSHI\s+(-?\d+)$", l2)
                
                if m1 and m2 and l3 in ("ADD", "SUB", "MUL", "DIV"):
                    v1 = int(m1.group(1))
                    v2 = int(m2.group(1))
                    
                    if l3 == "ADD": res = v1 + v2
                    elif l3 == "SUB": res = v1 - v2
                    elif l3 == "MUL": res = v1 * v2
                    elif l3 == "DIV": 
                        if v2 == 0:
                            new_lines.append(l1)
                            i += 1
                            continue
                        res = v1 // v2
                    
                    new_lines.append(f"PUSHI {res}")
                    changed = True
                    i += 3
                    continue

            new_lines.append(lines[i])
            i += 1
            
        lines = new_lines

    return "\n".join(lines)
