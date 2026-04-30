from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any, List, Optional


# ─────────────────────────────────────────────────────────────
# Classe base abstracta
# ─────────────────────────────────────────────────────────────

class ASTNode(ABC):
    """Classe base de todos os nodos da AST."""

    def __init__(self, **kwargs: Any) -> None:
        for key, value in kwargs.items():
            setattr(self, key, value)

    @abstractmethod
    def to_string(self, indent: int = 0) -> str:
        """Representação textual do nodo (com indentação opcional)."""

    def _ind(self, indent: int) -> str:
        return "  " * indent

    def _child(self, node: Optional["ASTNode"], indent: int) -> str:
        if node is None:
            return f"{self._ind(indent + 1)}None\n"
        return node.to_string(indent + 1)

    def _children(self, nodes: List[Optional["ASTNode"]], indent: int) -> str:
        return "".join(self._child(n, indent) for n in nodes)


# ─────────────────────────────────────────────────────────────
# Estrutura de topo
# ─────────────────────────────────────────────────────────────

class ProgramNode(ASTNode):
    """Nodo raiz — program : executableProgram EOF"""

    def __init__(self, units: List["ProgramUnitNode"]) -> None:
        super().__init__(units=units)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}Program\n"
        s += self._children(self.units, indent)
        return s


class ExecutableProgramNode(ASTNode):
    """executableProgram : programUnit+"""

    def __init__(self, units: List["ProgramUnitNode"]) -> None:
        super().__init__(units=units)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}ExecutableProgram\n"
        s += self._children(self.units, indent)
        return s


# ─────────────────────────────────────────────────────────────
# Programa principal
# ─────────────────────────────────────────────────────────────

class MainProgramNode(ASTNode):
    """mainProgram : programStmt? mainRange"""

    def __init__(
        self,
        name: Optional[str],
        body: Optional["BodyNode"],
        internal_subprograms: List["ProgramUnitNode"],
    ) -> None:
        super().__init__(name=name, body=body, internal_subprograms=internal_subprograms)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}MainProgram(name={self.name})\n"
        if self.body:
            s += self._child(self.body, indent)
        for sp in self.internal_subprograms:
            s += self._child(sp, indent)
        return s


# ─────────────────────────────────────────────────────────────
# Corpo
# ─────────────────────────────────────────────────────────────

class BodyNode(ASTNode):
    """body : bodyConstruct+"""

    def __init__(self, constructs: List["BodyConstructNode"]) -> None:
        super().__init__(constructs=constructs)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}Body\n"
        s += self._children(self.constructs, indent)
        return s


# Marcador de união — cada bodyConstruct é spec ou exec
BodyConstructNode = ASTNode  # alias semântico


# ─────────────────────────────────────────────────────────────
# Declarações de tipo
# ─────────────────────────────────────────────────────────────

class TypeDeclarationNode(ASTNode):
    """typeDeclarationStmt : typeSpec entityDeclList"""

    def __init__(
        self,
        type_spec: "TypeSpecNode",
        attrs: List["AttrSpecNode"],
        entities: List["EntityDeclNode"],
    ) -> None:
        super().__init__(type_spec=type_spec, attrs=attrs, entities=entities)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}TypeDeclaration\n"
        s += self._child(self.type_spec, indent)
        for a in self.attrs:
            s += self._child(a, indent)
        for e in self.entities:
            s += self._child(e, indent)
        return s


class TypeSpecNode(ASTNode):
    """typeSpec — tipo base (INTEGER, REAL, LOGICAL, CHARACTER, DOUBLE PRECISION)"""

    def __init__(self, name: str, kind_expr: Optional["ExprNode"] = None, char_len: Optional["ExprNode"] = None) -> None:
        super().__init__(name=name, kind_expr=kind_expr, char_len=char_len)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}TypeSpec({self.name})\n"
        if self.kind_expr:
            s += self._child(self.kind_expr, indent)
        if self.char_len:
            s += self._child(self.char_len, indent)
        return s


class AttrParameterNode(ASTNode):
    """attrSpec : PARAMETER"""

    def __init__(self) -> None:
        super().__init__()

    def to_string(self, indent: int = 0) -> str:
        return f"{self._ind(indent)}AttrParameter\n"


AttrSpecNode = ASTNode  # union alias


class EntityDeclNode(ASTNode):
    """entityDecl — declaração de uma variável/array com dimensão e/ou valor inicial"""

    def __init__(
        self,
        name: str,
        array_spec: Optional["ArraySpecNode"] = None,
        char_length: Optional["ExprNode"] = None,
        init_expr: Optional["ExprNode"] = None,
    ) -> None:
        super().__init__(name=name, array_spec=array_spec, char_length=char_length, init_expr=init_expr)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}EntityDecl({self.name})\n"
        if self.array_spec:
            # Novo: verifica se é uma lista (explicitShapeSpecList) ou um só nó
            if isinstance(self.array_spec, list):
                s += self._children(self.array_spec, indent)
            else:
                s += self._child(self.array_spec, indent)
        if self.char_length:
            s += self._child(self.char_length, indent)
        if self.init_expr:
            s += self._child(self.init_expr, indent)
        return s


# ─────────────────────────────────────────────────────────────
# Especificações de array
# ─────────────────────────────────────────────────────────────

class ExplicitShapeSpecNode(ASTNode):
    """explicitShapeSpec : [lower:] upper"""

    def __init__(self, upper: "ExprNode", lower: Optional["ExprNode"] = None) -> None:
        super().__init__(upper=upper, lower=lower)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}ExplicitShapeSpec\n"
        if self.lower:
            s += self._child(self.lower, indent)
        s += self._child(self.upper, indent)
        return s


class AssumedSizeSpecNode(ASTNode):
    """assumedSizeSpec — A(*) ou A(n:*)"""

    def __init__(
        self,
        explicit_dims: List["ExplicitShapeSpecNode"],
        lower_star: Optional["ExprNode"] = None,
    ) -> None:
        super().__init__(explicit_dims=explicit_dims, lower_star=lower_star)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}AssumedSizeSpec\n"
        for d in self.explicit_dims:
            s += self._child(d, indent)
        if self.lower_star:
            s += self._child(self.lower_star, indent)
        return s


ArraySpecNode = ASTNode  # union alias


# ─────────────────────────────────────────────────────────────
# PARAMETER
# ─────────────────────────────────────────────────────────────

class ParameterStmtNode(ASTNode):
    """parameterStmt : PARAMETER(namedConstantDefList)"""

    def __init__(self, defs: List["NamedConstantDefNode"]) -> None:
        super().__init__(defs=defs)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}ParameterStmt\n"
        s += self._children(self.defs, indent)
        return s


class NamedConstantDefNode(ASTNode):
    """namedConstantDef : NAME = expression"""

    def __init__(self, name: str, value: "ExprNode") -> None:
        super().__init__(name=name, value=value)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}NamedConstantDef({self.name})\n"
        s += self._child(self.value, indent)
        return s


# ─────────────────────────────────────────────────────────────
# Atribuição
# ─────────────────────────────────────────────────────────────

class AssignmentNode(ASTNode):
    """assignmentStmt : NAME [( sectionSubscriptList )] = expression"""

    def __init__(
        self,
        name: str,
        subscripts: Optional[List["SectionSubscriptNode"]],
        value: "ExprNode",
    ) -> None:
        super().__init__(name=name, subscripts=subscripts, value=value)

    def to_string(self, indent: int = 0) -> str:
        subs = f"[{len(self.subscripts)} subscripts]" if self.subscripts else ""
        s = f"{self._ind(indent)}Assignment({self.name}{subs})\n"
        if self.subscripts:
            for sub in self.subscripts:
                s += self._child(sub, indent)
        s += self._child(self.value, indent)
        return s


# ─────────────────────────────────────────────────────────────
# Controlo de fluxo — IF
# ─────────────────────────────────────────────────────────────

class IfConstructNode(ASTNode):
    """ifConstruct : IF(cond) THEN body [ELSEIF...]* [ELSE...]? ENDIF"""

    def __init__(
        self,
        condition: "ExprNode",
        then_body: Optional["BodyNode"],
        elseif_clauses: List["ElseIfClauseNode"],
        else_body: Optional["BodyNode"],
    ) -> None:
        super().__init__(
            condition=condition,
            then_body=then_body,
            elseif_clauses=elseif_clauses,
            else_body=else_body,
        )

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}IfConstruct\n"
        s += self._child(self.condition, indent)
        if self.then_body:
            s += self._child(self.then_body, indent)
        for clause in self.elseif_clauses:
            s += self._child(clause, indent)
        if self.else_body:
            s += f"{self._ind(indent + 1)}ElseBody\n"
            s += self.else_body.to_string(indent + 2)
        return s


class ElseIfClauseNode(ASTNode):
    """elseIfConstruct : ELSEIF(cond) THEN body?"""

    def __init__(self, condition: "ExprNode", body: Optional["BodyNode"]) -> None:
        super().__init__(condition=condition, body=body)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}ElseIfClause\n"
        s += self._child(self.condition, indent)
        if self.body:
            s += self._child(self.body, indent)
        return s


class IfStmtNode(ASTNode):
    """ifStmt : IF(cond) actionStmt  (IF de uma linha)"""

    def __init__(self, condition: "ExprNode", action: "ASTNode") -> None:
        super().__init__(condition=condition, action=action)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}IfStmt\n"
        s += self._child(self.condition, indent)
        s += self._child(self.action, indent)
        return s


# ─────────────────────────────────────────────────────────────
# Controlo de fluxo — DO
# ─────────────────────────────────────────────────────────────

class LabelDoNode(ASTNode):
    """labelDoStmt : DO ICON loopControl body ICON actionStmt"""

    def __init__(
        self,
        label: int,
        loop_control: Optional["IterLoopControlNode"],
        body: "BodyNode",
        end_label: int,
        end_action: "ASTNode",
    ) -> None:
        super().__init__(label=label, loop_control=loop_control, body=body,
                         end_label=end_label, end_action=end_action)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}LabelDo(label={self.label})\n"
        if self.loop_control:
            s += self._child(self.loop_control, indent)
        s += self._child(self.body, indent)
        return s


class BlockDoNode(ASTNode):
    """blockDoConstruct : DO [loopControl] body ENDDO"""

    def __init__(
        self,
        do_label: Optional[str],
        loop_control: Optional["IterLoopControlNode"],
        body: "BodyNode",
    ) -> None:
        super().__init__(do_label=do_label, loop_control=loop_control, body=body)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}BlockDo"
        if self.do_label:
            s += f"(label={self.do_label})"
        s += "\n"
        if self.loop_control:
            s += self._child(self.loop_control, indent)
        s += self._child(self.body, indent)
        return s


class IterLoopControlNode(ASTNode):
    """loopControl : NAME = start, stop [, step]"""

    def __init__(
        self,
        var: str,
        start: "ExprNode",
        stop: "ExprNode",
        step: Optional["ExprNode"] = None,
    ) -> None:
        super().__init__(var=var, start=start, stop=stop, step=step)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}IterLoopControl(var={self.var})\n"
        s += self._child(self.start, indent)
        s += self._child(self.stop, indent)
        if self.step:
            s += self._child(self.step, indent)
        return s


class WhileLoopControlNode(ASTNode):
    """loopControl : WHILE(cond)"""

    def __init__(self, condition: "ExprNode") -> None:
        super().__init__(condition=condition)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}WhileLoopControl\n"
        s += self._child(self.condition, indent)
        return s


# ─────────────────────────────────────────────────────────────
# Controlo — GOTO, CONTINUE, STOP, RETURN
# ─────────────────────────────────────────────────────────────

class GotoNode(ASTNode):
    """gotoStmt : GOTO ICON"""

    def __init__(self, label: int) -> None:
        super().__init__(label=label)

    def to_string(self, indent: int = 0) -> str:
        return f"{self._ind(indent)}Goto(label={self.label})\n"


class ContinueNode(ASTNode):
    """continueStmt : CONTINUE"""

    def __init__(self) -> None:
        super().__init__()

    def to_string(self, indent: int = 0) -> str:
        return f"{self._ind(indent)}Continue\n"


class StopNode(ASTNode):
    """stopStmt : STOP [code]"""

    def __init__(self, code: Optional[Any] = None) -> None:
        super().__init__(code=code)

    def to_string(self, indent: int = 0) -> str:
        return f"{self._ind(indent)}Stop(code={self.code})\n"


class ReturnNode(ASTNode):
    """returnStmt : RETURN [expression]"""

    def __init__(self, value: Optional["ExprNode"] = None) -> None:
        super().__init__(value=value)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}Return\n"
        if self.value:
            s += self._child(self.value, indent)
        return s


# ─────────────────────────────────────────────────────────────
# I/O — PRINT e READ
# ─────────────────────────────────────────────────────────────

class PrintStmtNode(ASTNode):
    """printStmt : PRINT *, [outputItemList]"""

    def __init__(self, items: List["ExprNode"]) -> None:
        super().__init__(items=items)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}PrintStmt\n"
        s += self._children(self.items, indent)
        return s


class ReadStmtNode(ASTNode):
    """readStmt : READ * , [inputItemList]"""

    def __init__(self, items: List["InputItemNode"]) -> None:
        super().__init__(items=items)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}ReadStmt\n"
        s += self._children(self.items, indent)
        return s


class InputItemNode(ASTNode):
    """inputItem : NAME [ ( sectionSubscriptList ) ]"""

    def __init__(self, name: str, subscripts: Optional[List["SectionSubscriptNode"]] = None) -> None:
        super().__init__(name=name, subscripts=subscripts)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}InputItem({self.name})\n"
        if self.subscripts:
            for sub in self.subscripts:
                s += self._child(sub, indent)
        return s


# ─────────────────────────────────────────────────────────────
# Subprogramas — SUBROUTINE
# ─────────────────────────────────────────────────────────────

class SubroutineNode(ASTNode):
    """subroutineSubprogram : SUBROUTINE name (params) body? END"""

    def __init__(
        self,
        name: str,
        params: List[str],
        body: Optional["BodyNode"],
        recursive: bool = False,
    ) -> None:
        super().__init__(name=name, params=params, body=body, recursive=recursive)

    def to_string(self, indent: int = 0) -> str:
        rec = "RECURSIVE " if self.recursive else ""
        s = f"{self._ind(indent)}{rec}Subroutine({self.name}, params={self.params})\n"
        if self.body:
            s += self._child(self.body, indent)
        return s


class CallStmtNode(ASTNode):
    """callStmt : CALL name [(args)]"""

    def __init__(self, name: str, args: List["SubroutineArgNode"]) -> None:
        super().__init__(name=name, args=args)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}Call({self.name})\n"
        s += self._children(self.args, indent)
        return s


class SubroutineArgNode(ASTNode):
    """subroutineArg : expression"""

    def __init__(self, value: "ExprNode", keyword: Optional[str] = None) -> None:
        super().__init__(value=value, keyword=keyword)

    def to_string(self, indent: int = 0) -> str:
        kw = f"keyword={self.keyword}" if self.keyword else ""
        s = f"{self._ind(indent)}SubroutineArg({kw})\n"
        s += self._child(self.value, indent)
        return s


# ─────────────────────────────────────────────────────────────
# Subprogramas — FUNCTION
# ─────────────────────────────────────────────────────────────

class FunctionNode(ASTNode):
    """functionSubprogram : FUNCTION name (params) body? END"""

    def __init__(
        self,
        name: str,
        type_spec: Optional["TypeSpecNode"],
        params: List[str],
        result_var: Optional[str],
        body: Optional["BodyNode"],
        recursive: bool = False,
    ) -> None:
        super().__init__(
            name=name, type_spec=type_spec, params=params,
            result_var=result_var, body=body, recursive=recursive,
        )

    def to_string(self, indent: int = 0) -> str:
        rec = "RECURSIVE " if self.recursive else ""
        res = f", result={self.result_var}" if self.result_var else ""
        s = f"{self._ind(indent)}{rec}Function({self.name}, params={self.params}{res})\n"
        if self.type_spec:
            s += self._child(self.type_spec, indent)
        if self.body:
            s += self._child(self.body, indent)
        return s


# ─────────────────────────────────────────────────────────────
# Expressões
# ─────────────────────────────────────────────────────────────

ExprNode = ASTNode  # alias semântico


class BinaryOpNode(ASTNode):
    """Operação binária: left op right"""

    def __init__(self, op: str, left: "ExprNode", right: "ExprNode") -> None:
        super().__init__(op=op, left=left, right=right)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}BinaryOp({self.op})\n"
        s += self._child(self.left, indent)
        s += self._child(self.right, indent)
        return s


class UnaryOpNode(ASTNode):
    """Operação unária: op operand  (ex: .NOT., unário +/-)"""

    def __init__(self, op: str, operand: "ExprNode") -> None:
        super().__init__(op=op, operand=operand)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}UnaryOp({self.op})\n"
        s += self._child(self.operand, indent)
        return s


class VariableNode(ASTNode):
    """primary : NAME  (variável escalar)"""

    def __init__(self, name: str) -> None:
        super().__init__(name=name)

    def to_string(self, indent: int = 0) -> str:
        return f"{self._ind(indent)}Variable({self.name})\n"


class ArrayAccessNode(ASTNode):
    """primary : NAME ( sectionSubscriptList )"""

    def __init__(self, name: str, subscripts: List["SectionSubscriptNode"]) -> None:
        super().__init__(name=name, subscripts=subscripts)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}ArrayAccess({self.name})\n"
        s += self._children(self.subscripts, indent)
        return s


class FuncCallNoArgsNode(ASTNode):
    """primary : NAME ()"""

    def __init__(self, name: str) -> None:
        super().__init__(name=name)

    def to_string(self, indent: int = 0) -> str:
        return f"{self._ind(indent)}FuncCallNoArgs({self.name})\n"


class IntLiteralNode(ASTNode):
    """unsignedArithmeticConstant : ICON"""

    def __init__(self, value: int) -> None:
        super().__init__(value=value)

    def to_string(self, indent: int = 0) -> str:
        return f"{self._ind(indent)}IntLiteral({self.value})\n"


class RealLiteralNode(ASTNode):
    """unsignedArithmeticConstant : RDCON"""

    def __init__(self, value: float) -> None:
        super().__init__(value=value)

    def to_string(self, indent: int = 0) -> str:
        return f"{self._ind(indent)}RealLiteral({self.value})\n"


class StringLiteralNode(ASTNode):
    """primary : SCON"""

    def __init__(self, value: str) -> None:
        super().__init__(value=value)

    def to_string(self, indent: int = 0) -> str:
        return f"{self._ind(indent)}StringLiteral('{self.value}')\n"


class LogicalLiteralNode(ASTNode):
    """logicalConstant : TRUE | FALSE"""

    def __init__(self, value: bool) -> None:
        super().__init__(value=value)

    def to_string(self, indent: int = 0) -> str:
        return f"{self._ind(indent)}LogicalLiteral({self.value})\n"


# ─────────────────────────────────────────────────────────────
# Subscritos de array
# ─────────────────────────────────────────────────────────────

class SubscriptNode(ASTNode):
    """sectionSubscript : expression (índice simples)"""

    def __init__(self, index: "ExprNode") -> None:
        super().__init__(index=index)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}Subscript\n"
        s += self._child(self.index, indent)
        return s


class SubscriptSectionNode(ASTNode):
    """sectionSubscript : lower? : upper? [: stride]"""

    def __init__(
        self,
        lower: Optional["ExprNode"] = None,
        upper: Optional["ExprNode"] = None,
        stride: Optional["ExprNode"] = None,
    ) -> None:
        super().__init__(lower=lower, upper=upper, stride=stride)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}SubscriptSection\n"
        if self.lower:
            s += self._child(self.lower, indent)
        if self.upper:
            s += self._child(self.upper, indent)
        if self.stride:
            s += self._child(self.stride, indent)
        return s


SectionSubscriptNode = ASTNode  # union alias


# ─────────────────────────────────────────────────────────────
# Union alias para ProgramUnitNode
# ─────────────────────────────────────────────────────────────

ProgramUnitNode = ASTNode  # MainProgramNode | FunctionNode | SubroutineNode