from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any, List, Optional

from context import Context, FortranType, ScopeKind, SymbolKind, ArrayDimension, make_array, make_variable, make_parameter



# Classe abstracta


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

    def to_vm(self, context: Context) -> str:
        code = []
        for attr in vars(self).values():
            if isinstance(attr, ASTNode):
                code.append(attr.to_vm(context))
            elif isinstance(attr, list):
                for item in attr:
                    if isinstance(item, ASTNode):
                        code.append(item.to_vm(context))
        return _vm_lines(*code)




# Estrutura de topo


class ProgramNode(ASTNode):
    """Nodo raiz - program : executableProgram EOF"""

    def __init__(self, units: List["ProgramUnitNode"]) -> None:
        super().__init__(units=units)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}Program\n"
        s += self._children(self.units, indent)
        return s

    def to_vm(self, context: Context) -> str:
        return _vm_lines(*(unit.to_vm(context) for unit in self.units))


class ExecutableProgramNode(ASTNode):
    """executableProgram : programUnit+"""

    def __init__(self, units: List["ProgramUnitNode"]) -> None:
        super().__init__(units=units)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}ExecutableProgram\n"
        s += self._children(self.units, indent)
        return s

    def to_vm(self, context: Context) -> str:
        return _vm_lines(*(unit.to_vm(context) for unit in self.units))



# Programa principal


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

    def to_vm(self, context: Context) -> str:
        context.enter_scope(self.name or "MAIN", ScopeKind.PROGRAM)
        code = []
        if self.body:
            code.append(self.body.to_vm(context))
        code.extend(sub.to_vm(context) for sub in self.internal_subprograms)
        context.exit_scope()
        return _vm_lines(*code)



# Corpo


class BodyNode(ASTNode):
    """body : bodyConstruct+"""

    def __init__(self, constructs: List["BodyConstructNode"]) -> None:
        super().__init__(constructs=constructs)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}Body\n"
        s += self._children(self.constructs, indent)
        return s

    def to_vm(self, context: Context) -> str:
        return _vm_lines(*(construct.to_vm(context) for construct in self.constructs))


BodyConstructNode = ASTNode  



# Declarações de tipo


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

    def to_vm(self, context: Context) -> str:
        fort_type = FortranType.from_str(self.type_spec.name)
        code = []

        for entity in self.entities:
            specs = _vm_array_specs(entity)
            is_array = bool(specs)
            is_dynamic = any(
                isinstance(spec, ExplicitShapeSpecNode)
                and (
                    not _vm_is_constant(spec.upper)
                    or (spec.lower is not None and not _vm_is_constant(spec.lower))
                )
                for spec in specs
            )
            size = 1 if is_dynamic else _vm_static_array_size(specs)

            symbol = make_array(entity.name, fort_type, [ArrayDimension() for _ in specs]) if is_array else make_variable(entity.name, fort_type)
            existing = context.lookup_local(entity.name)
            if existing and is_array:
                key = entity.name.upper()
                existing.fort_type = fort_type
                existing.kind = SymbolKind.ARRAY
                existing.dims = [ArrayDimension() for _ in specs]
                context.parameter_refs.add(key)
                context.array_storage[key] = "parameter"
                context.array_lower_bounds[key] = [
                    spec.lower if isinstance(spec, ExplicitShapeSpecNode) and spec.lower else IntLiteralNode(1)
                    for spec in specs
                ]
                continue
            if existing and entity.name.upper() in context.parameter_refs:
                existing.fort_type = fort_type
                continue
            if existing:
                existing.fort_type = fort_type
                continue
            if context.declare(symbol):
                context.symbol_offsets[symbol.name.upper()] = context.next_offset
                context.next_offset += 1 if is_dynamic else size
                if is_array:
                    key = symbol.name.upper()
                    context.array_storage[key] = "dynamic" if is_dynamic else "static"
                    context.array_lower_bounds[key] = [
                        spec.lower if isinstance(spec, ExplicitShapeSpecNode) and spec.lower else IntLiteralNode(1)
                        for spec in specs
                    ]
                if context.in_subprogram:
                    code.extend("PUSHI 0" for _ in range(1 if is_dynamic else size))

            if is_dynamic:
                code.extend([_vm_array_element_count(specs, context), "ALLOCN", _vm_variable_store(context, entity.name)])

            if entity.init_expr:
                code.extend([entity.init_expr.to_vm(context), _vm_variable_store(context, entity.name)])

        return _vm_lines(*code)


class TypeSpecNode(ASTNode):
    """typeSpec - tipo base (INTEGER, REAL, LOGICAL, CHARACTER)"""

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

    def to_vm(self, context: Context) -> str:
        return ""


AttrSpecNode = ASTNode  


class EntityDeclNode(ASTNode):
    """entityDecl - declaração de uma variável/array com dimensão e/ou valor inicial"""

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
            if isinstance(self.array_spec, list):
                s += self._children(self.array_spec, indent)
            else:
                s += self._child(self.array_spec, indent)
        if self.char_length:
            s += self._child(self.char_length, indent)
        if self.init_expr:
            s += self._child(self.init_expr, indent)
        return s

    def to_vm(self, context: Context) -> str:
        return ""



# Especificações de array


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
    """assumedSizeSpec - A(*) ou A(n:*)"""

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


ArraySpecNode = ASTNode  



# PARAMETER


class ParameterStmtNode(ASTNode):
    """parameterStmt : PARAMETER(namedConstantDefList)"""

    def __init__(self, defs: List["NamedConstantDefNode"]) -> None:
        super().__init__(defs=defs)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}ParameterStmt\n"
        s += self._children(self.defs, indent)
        return s

    def to_vm(self, context: Context) -> str:
        return _vm_lines(*(definition.to_vm(context) for definition in self.defs))

class NamedConstantDefNode(ASTNode):
    """namedConstantDef : NAME = expression"""

    def __init__(self, name: str, value: "ExprNode") -> None:
        super().__init__(name=name, value=value)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}NamedConstantDef({self.name})\n"
        s += self._child(self.value, indent)
        return s

    def to_vm(self, context: Context) -> str:
        if self.name.upper() not in context.symbol_offsets:
            return ""
        return _vm_lines(self.value.to_vm(context), _vm_variable_store(context, self.name))



# Atribuição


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

    def to_vm(self, context: Context) -> str:
        if self.subscripts:
            return _vm_lines(
                _vm_address(context, self.name, self.subscripts),
                self.value.to_vm(context),
                "STORE 0",
            )
        return _vm_lines(self.value.to_vm(context), _vm_variable_store(context, self.name))



# Controlo de fluxo - IF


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

    def to_vm(self, context: Context) -> str:
        end_label = _vm_unique_label(context, "ifend")
        next_label = _vm_unique_label(context, "ifnext")
        code = [self.condition.to_vm(context), f"JZ {next_label}"]
        if self.then_body:
            code.append(self.then_body.to_vm(context))
        code.extend([f"JUMP {end_label}", f"{next_label}:"])

        for clause in self.elseif_clauses:
            next_label = _vm_unique_label(context, "ifnext")
            code.extend([clause.condition.to_vm(context), f"JZ {next_label}"])
            if clause.body:
                code.append(clause.body.to_vm(context))
            code.extend([f"JUMP {end_label}", f"{next_label}:"])

        if self.else_body:
            code.append(self.else_body.to_vm(context))
        code.append(f"{end_label}:")
        return _vm_lines(*code)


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

    def to_vm(self, context: Context) -> str:
        end_label = _vm_unique_label(context, "ifstmtend")
        return _vm_lines(self.condition.to_vm(context), f"JZ {end_label}", self.action.to_vm(context), f"{end_label}:")



# Controlo de fluxo - DO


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

    def to_vm(self, context: Context) -> str:
        return _do_loop_to_vm(self.loop_control, self.body, context, self.end_action)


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

    def to_vm(self, context: Context) -> str:
        return _do_loop_to_vm(self.loop_control, self.body, context)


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



# Controlo - GOTO, CONTINUE, STOP, RETURN


class GotoNode(ASTNode):
    """gotoStmt : GOTO ICON"""

    def __init__(self, label: int) -> None:
        super().__init__(label=label)

    def to_string(self, indent: int = 0) -> str:
        return f"{self._ind(indent)}Goto(label={self.label})\n"

    def to_vm(self, context: Context) -> str:
        return f"JUMP label{self.label}"


class LabeledStatementNode(ASTNode):
    def __init__(self, label: int, stmt: ASTNode) -> None:
        super().__init__(label=label, stmt=stmt)
    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}LabeledStatement(label={self.label})\n"
        s += self._child(self.stmt, indent)
        return s
    def to_vm(self, context: Context) -> str:
        return _vm_lines(f"label{self.label}:", self.stmt.to_vm(context))


class ContinueNode(ASTNode):
    """continueStmt : CONTINUE"""

    def __init__(self) -> None:
        super().__init__()

    def to_string(self, indent: int = 0) -> str:
        return f"{self._ind(indent)}Continue\n"

    def to_vm(self, context: Context) -> str:
        return ""


class StopNode(ASTNode):
    """stopStmt : STOP [code]"""

    def __init__(self, code: Optional[Any] = None) -> None:
        super().__init__(code=code)

    def to_string(self, indent: int = 0) -> str:
        return f"{self._ind(indent)}Stop(code={self.code})\n"

    def to_vm(self, context: Context) -> str:
        return "STOP"


class ReturnNode(ASTNode):
    """returnStmt : RETURN [expression]"""

    def __init__(self, value: Optional["ExprNode"] = None) -> None:
        super().__init__(value=value)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}Return\n"
        if self.value:
            s += self._child(self.value, indent)
        return s

    def to_vm(self, context: Context) -> str:
        code = []
        if self.value:
            code.append(self.value.to_vm(context))
        if context.next_offset > 0:
            code.append(f"POP {context.next_offset}")
        code.append("RETURN")
        return _vm_lines(*code)



# I/O - PRINT e READ


class PrintStmtNode(ASTNode):
    """printStmt : PRINT *, [outputItemList]"""

    def __init__(self, items: List["ExprNode"]) -> None:
        super().__init__(items=items)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}PrintStmt\n"
        s += self._children(self.items, indent)
        return s

    def to_vm(self, context: Context) -> str:
        code = []
        for item in self.items:
            code.append(item.to_vm(context))
            expr_type = _vm_infer_type(context, item)
            if expr_type == FortranType.REAL:
                code.append("WRITEF")
            elif expr_type == FortranType.CHARACTER:
                code.append("WRITES")
            else:
                code.append("WRITEI")
        code.append("WRITELN")
        return _vm_lines(*code)


class ReadStmtNode(ASTNode):
    """readStmt : READ * , [inputItemList]"""

    def __init__(self, items: List["InputItemNode"]) -> None:
        super().__init__(items=items)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}ReadStmt\n"
        s += self._children(self.items, indent)
        return s

    def to_vm(self, context: Context) -> str:
        code = []
        for item in self.items:
            code.append("READ")
            sym = context.lookup(item.name)
            if not sym:
                context.error(f"Undefined variable in READ: {item.name}")
                continue
            if sym.fort_type == FortranType.INTEGER:
                code.append("ATOI")
            elif sym.fort_type == FortranType.REAL:
                code.append("ATOF")

            if item.subscripts:
                code.extend([_vm_address(context, item.name, item.subscripts), "SWAP", "STORE 0"])
            else:
                code.append(_vm_variable_store(context, item.name))
        return _vm_lines(*code)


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

    def to_vm(self, context: Context) -> str:
        return ""



# Subprogramas - SUBROUTINE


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

    def to_vm(self, context: Context) -> str:
        old_offsets = context.symbol_offsets
        old_next = context.next_offset
        old_subprogram = context.in_subprogram
        old_parameter_refs = context.parameter_refs
        context.symbol_offsets = {}
        context.next_offset = 0
        context.in_subprogram = True
        context.parameter_refs = {param.upper() for param in self.params}
        context.enter_scope(self.name, ScopeKind.SUBROUTINE)

        code = [f"\n// --- Subroutine {self.name} ---", f"{self.name.lower()}:"]
        num_params = len(self.params)
        for i, param in enumerate(self.params):
            context.symbol_offsets[param.upper()] = i - num_params
            context.declare(make_variable(param, FortranType.INTEGER))
        if self.body:
            body_code = self.body.to_vm(context)
            code.append(body_code)
        else:
            body_code = ""
        last_instruction = body_code.strip().splitlines()[-1] if body_code.strip() else ""
        if last_instruction != "RETURN":
            if context.next_offset > 0:
                code.append(f"POP {context.next_offset}")
            code.append("RETURN")

        context.exit_scope()
        context.symbol_offsets = old_offsets
        context.next_offset = old_next
        context.in_subprogram = old_subprogram
        context.parameter_refs = old_parameter_refs
        return _vm_lines(*code)


class CallStmtNode(ASTNode):
    """callStmt : CALL name [(args)]"""

    def __init__(self, name: str, args: List["SubroutineArgNode"]) -> None:
        super().__init__(name=name, args=args)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}Call({self.name})\n"
        s += self._children(self.args, indent)
        return s

    def to_vm(self, context: Context) -> str:
        arg_code, cleanup_count = _vm_call_arguments(context, [arg.value for arg in self.args])
        cleanup = f"POP {cleanup_count}" if cleanup_count else ""
        return _vm_lines(arg_code, f"PUSHA {self.name.lower()}", "CALL", cleanup)


class SubroutineArgNode(ASTNode):
    """subroutineArg : expression"""

    def __init__(self, value: "ExprNode", keyword: Optional[str] = None) -> None:
        super().__init__(value=value, keyword=keyword)

    def to_string(self, indent: int = 0) -> str:
        kw = f"keyword={self.keyword}" if self.keyword else ""
        s = f"{self._ind(indent)}SubroutineArg({kw})\n"
        s += self._child(self.value, indent)
        return s

    def to_vm(self, context: Context) -> str:
        return _vm_reference_arg(context, self.value)



# Subprogramas - FUNCTION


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

    def to_vm(self, context: Context) -> str:
        old_offsets = context.symbol_offsets
        old_next = context.next_offset
        old_subprogram = context.in_subprogram
        old_parameter_refs = context.parameter_refs
        context.symbol_offsets = {}
        context.next_offset = 0
        context.in_subprogram = True
        context.parameter_refs = set()
        context.enter_scope(self.name, ScopeKind.FUNCTION)

        code = [f"\n// --- Function {self.name} ---", f"{self.name.lower()}:"]
        num_params = len(self.params)
        for i, param in enumerate(self.params):
            context.symbol_offsets[param.upper()] = i - num_params
            context.declare(make_variable(param, FortranType.INTEGER))
        result_name = self.result_var or self.name
        context.symbol_offsets[result_name.upper()] = -num_params

        if self.body:
            body_code = self.body.to_vm(context)
            code.append(body_code)
        else:
            body_code = ""
        last_instruction = body_code.strip().splitlines()[-1] if body_code.strip() else ""
        if last_instruction != "RETURN":
            if context.next_offset > 0:
                code.append(f"POP {context.next_offset}")
            code.append("RETURN")

        context.exit_scope()
        context.symbol_offsets = old_offsets
        context.next_offset = old_next
        context.in_subprogram = old_subprogram
        context.parameter_refs = old_parameter_refs
        return _vm_lines(*code)



# Expressões


ExprNode = ASTNode 


class BinaryOpNode(ASTNode):
    """Operação binária: left op right"""

    def __init__(self, op: str, left: "ExprNode", right: "ExprNode") -> None:
        super().__init__(op=op, left=left, right=right)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}BinaryOp({self.op})\n"
        s += self._child(self.left, indent)
        s += self._child(self.right, indent)
        return s

    def to_vm(self, context: Context) -> str:
        code = [self.left.to_vm(context), self.right.to_vm(context)]
        if self.op == "**":
            code.extend(["PUSHA pow", "CALL", "POP 1"])
        else:
            mapping = {
                "+": "ADD",
                "-": "SUB",
                "*": "MUL",
                "/": "DIV",
                "<": "INF",
                ".LT.": "INF",
                "<=": "INFEQ",
                ".LE.": "INFEQ",
                ">": "SUP",
                ".GT.": "SUP",
                ">=": "SUPEQ",
                ".GE.": "SUPEQ",
                "==": "EQUAL",
                ".EQ.": "EQUAL",
                "/=": "EQUAL\nNOT",
                ".NE.": "EQUAL\nNOT",
                "LAND": "AND",
                "LOR": "OR",
                "EQV": "EQUAL",
                "NEQV": "EQUAL\nNOT",
            }
            op = mapping.get(self.op)
            if op:
                if op in ("SUP", "INF", "SUPEQ", "INFEQ", "ADD", "SUB", "MUL", "DIV") and (
                    _vm_infer_type(context, self.left) == FortranType.REAL or
                    _vm_infer_type(context, self.right) == FortranType.REAL
                ):
                    op = "F" + op
                code.append(op)
            else:
                context.error(f"Unsupported binary operator: {self.op}")
        return _vm_lines(*code)


class UnaryOpNode(ASTNode):
    """Operação unária: op operand  (ex: .NOT., unário +/-)"""

    def __init__(self, op: str, operand: "ExprNode") -> None:
        super().__init__(op=op, operand=operand)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}UnaryOp({self.op})\n"
        s += self._child(self.operand, indent)
        return s

    def to_vm(self, context: Context) -> str:
        code = [self.operand.to_vm(context)]
        if self.op == "-":
            code.extend(["PUSHI -1", "MUL"])
        elif self.op in ("NOT", ".NOT."):
            code.append("NOT")
        return _vm_lines(*code)


class VariableNode(ASTNode):
    """primary : NAME  (variável escalar)"""

    def __init__(self, name: str) -> None:
        super().__init__(name=name)

    def to_string(self, indent: int = 0) -> str:
        return f"{self._ind(indent)}Variable({self.name})\n"

    def to_vm(self, context: Context) -> str:
        return _vm_variable_load(context, self.name)


class ArrayAccessNode(ASTNode):
    """primary : NAME ( sectionSubscriptList )"""

    def __init__(self, name: str, subscripts: List["SectionSubscriptNode"]) -> None:
        super().__init__(name=name, subscripts=subscripts)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}ArrayAccess({self.name})\n"
        s += self._children(self.subscripts, indent)
        return s

    def to_vm(self, context: Context) -> str:
        symbol = context.lookup(self.name)
        if not symbol or not symbol.is_array():
            return _vm_function_call(context, self.name, self.subscripts)
        return _vm_lines(_vm_address(context, self.name, self.subscripts), "LOAD 0")


class FuncCallNoArgsNode(ASTNode):
    """primary : NAME ()"""

    def __init__(self, name: str) -> None:
        super().__init__(name=name)

    def to_string(self, indent: int = 0) -> str:
        return f"{self._ind(indent)}FuncCallNoArgs({self.name})\n"

    def to_vm(self, context: Context) -> str:
        return _vm_lines(f"PUSHA {self.name.lower()}", "CALL")


class IntLiteralNode(ASTNode):
    """unsignedArithmeticConstant : ICON"""

    def __init__(self, value: int) -> None:
        super().__init__(value=value)

    def to_string(self, indent: int = 0) -> str:
        return f"{self._ind(indent)}IntLiteral({self.value})\n"

    def to_vm(self, context: Context) -> str:
        return f"PUSHI {self.value}"


class RealLiteralNode(ASTNode):
    """unsignedArithmeticConstant : RDCON"""

    def __init__(self, value: float) -> None:
        super().__init__(value=value)

    def to_string(self, indent: int = 0) -> str:
        return f"{self._ind(indent)}RealLiteral({self.value})\n"

    def to_vm(self, context: Context) -> str:
        return f"PUSHF {self.value}"


class StringLiteralNode(ASTNode):
    """primary : SCON"""

    def __init__(self, value: str) -> None:
        super().__init__(value=value)

    def to_string(self, indent: int = 0) -> str:
        return f"{self._ind(indent)}StringLiteral('{self.value}')\n"

    def to_vm(self, context: Context) -> str:
        return f'PUSHS "{self.value}"'


class LogicalLiteralNode(ASTNode):
    """logicalConstant : TRUE | FALSE"""

    def __init__(self, value: bool) -> None:
        super().__init__(value=value)

    def to_string(self, indent: int = 0) -> str:
        return f"{self._ind(indent)}LogicalLiteral({self.value})\n"

    def to_vm(self, context: Context) -> str:
        return "PUSHI 1" if self.value else "PUSHI 0"



# Subscritos de array


class SubscriptNode(ASTNode):
    """sectionSubscript : expression (índice simples)"""

    def __init__(self, index: "ExprNode") -> None:
        super().__init__(index=index)

    def to_string(self, indent: int = 0) -> str:
        s = f"{self._ind(indent)}Subscript\n"
        s += self._child(self.index, indent)
        return s

    def to_vm(self, context: Context) -> str:
        return self.index.to_vm(context)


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


SectionSubscriptNode = ASTNode  


ProgramUnitNode = ASTNode  # MainProgramNode | FunctionNode | SubroutineNode



# Geração de código EWVM


def _vm_lines(*parts: str) -> str:
    return "\n".join(part for part in parts if part)


def _vm_unique_label(context: Context, prefix: str) -> str:
    context.label_count += 1
    return f"{prefix}{context.label_count}"


def _vm_array_specs(entity: EntityDeclNode) -> List[ASTNode]:
    if not entity.array_spec:
        return []
    return entity.array_spec if isinstance(entity.array_spec, list) else [entity.array_spec]


def _vm_is_constant(node: ASTNode) -> bool:
    return isinstance(node, IntLiteralNode)


def _vm_eval_constant(node: ASTNode) -> int:
    if isinstance(node, IntLiteralNode):
        return node.value
    return 1


def _vm_static_array_size(specs: List[ASTNode]) -> int:
    size = 1
    for spec in specs:
        if isinstance(spec, ExplicitShapeSpecNode):
            upper = _vm_eval_constant(spec.upper)
            lower = _vm_eval_constant(spec.lower) if spec.lower else 1
            size *= upper - lower + 1
    return size


def _vm_array_element_count(specs: List[ASTNode], context: Context) -> str:
    counts = []
    for spec in specs:
        if isinstance(spec, ExplicitShapeSpecNode):
            lower = spec.lower.to_vm(context) if spec.lower else "PUSHI 1"
            counts.append(_vm_lines(spec.upper.to_vm(context), lower, "SUB", "PUSHI 1", "ADD"))
        else:
            context.error("Assumed-size arrays are not supported in VM generation")
    if not counts:
        return "PUSHI 1"

    code = [counts[0]]
    for count in counts[1:]:
        code.extend([count, "MUL"])
    return _vm_lines(*code)


def _vm_variable_load(context: Context, name: str) -> str:
    offset = context.symbol_offsets.get(name.upper())
    if offset is None:
        context.error(f"Undefined variable: {name}")
        return ""
    if name.upper() in context.parameter_refs:
        return _vm_lines(f"PUSHL {offset}", "LOAD 0")
    return f"PUSHL {offset}" if context.in_subprogram else f"PUSHG {offset}"


def _vm_variable_store(context: Context, name: str) -> str:
    offset = context.symbol_offsets.get(name.upper())
    if offset is None:
        context.error(f"Undefined variable: {name}")
        return ""
    if name.upper() in context.parameter_refs:
        return _vm_lines(f"PUSHL {offset}", "SWAP", "STORE 0")
    return f"STOREL {offset}" if context.in_subprogram else f"STOREG {offset}"


def _vm_variable_address(context: Context, name: str) -> str:
    offset = context.symbol_offsets.get(name.upper())
    if offset is None:
        context.error(f"Undefined variable: {name}")
        return ""
    if name.upper() in context.parameter_refs:
        return f"PUSHL {offset}"
    base = "PUSHFP" if context.in_subprogram else "PUSHGP"
    return _vm_lines(base, f"PUSHI {offset}", "PADD")


def _vm_call_arguments(context: Context, args: List[ASTNode]) -> tuple[str, int]:
    expression_args = [_vm_needs_argument_temp(arg) for arg in args]
    temp_count = sum(1 for needs_temp in expression_args if needs_temp)

    code = []
    if context.in_subprogram:
        code.extend("PUSHI 0" for _ in range(temp_count))

    next_temp_index = 0
    for arg, needs_temp in zip(args, expression_args):
        if needs_temp:
            temp_offset = context.next_offset + next_temp_index
            next_temp_index += 1
            code.append(arg.to_vm(context))
            code.append(f"STOREL {temp_offset}" if context.in_subprogram else f"STOREG {temp_offset}")
            code.append(_vm_temp_address(context, temp_offset))
        else:
            code.append(_vm_reference_arg(context, arg))

    if not context.in_subprogram:
        context.next_offset += temp_count
        temp_count = 0
    return _vm_lines(*code), len(args) + temp_count


def _vm_needs_argument_temp(node: ASTNode) -> bool:
    if isinstance(node, VariableNode):
        return False
    if isinstance(node, ArrayAccessNode):
        return False
    if isinstance(node, UnaryOpNode) and node.op == "+":
        return _vm_needs_argument_temp(node.operand)
    return True


def _vm_temp_address(context: Context, offset: int) -> str:
    base = "PUSHFP" if context.in_subprogram else "PUSHGP"
    return _vm_lines(base, f"PUSHI {offset}", "PADD")


def _vm_reference_arg(context: Context, node: ASTNode) -> str:
    if isinstance(node, VariableNode):
        return _vm_variable_address(context, node.name)
    if isinstance(node, ArrayAccessNode):
        return _vm_address(context, node.name, node.subscripts)
    if isinstance(node, UnaryOpNode) and node.op == "+":
        return _vm_reference_arg(context, node.operand)
    context.error("Subroutine arguments must be variables")
    return node.to_vm(context)


def _vm_function_call(context: Context, name: str, args: List[ASTNode]) -> str:
    arg_code = [_vm_function_arg(context, arg) for arg in args]
    cleanup = f"POP {len(arg_code) - 1}" if len(arg_code) > 1 else ""
    return _vm_lines(*arg_code, f"PUSHA {name.lower()}", "CALL", cleanup)


def _vm_function_arg(context: Context, node: ASTNode) -> str:
    if isinstance(node, SubscriptNode):
        return _vm_function_arg(context, node.index)
    if isinstance(node, VariableNode) and _vm_is_array_symbol(context, node.name):
        return _vm_variable_address(context, node.name)
    return node.to_vm(context)


def _vm_is_array_symbol(context: Context, name: str) -> bool:
    key = name.upper()
    symbol = context.lookup(name)
    return key in context.array_storage or bool(symbol and symbol.is_array())


def _vm_address(context: Context, name: str, subscripts: Optional[List[ASTNode]]) -> str:
    key = name.upper()
    offset = context.symbol_offsets.get(key)
    if offset is None:
        context.error(f"Undefined array: {name}")
        return ""

    storage = context.array_storage.get(key, "static")
    if storage == "dynamic":
        code = [_vm_variable_load(context, name)]
    elif key in context.parameter_refs:
        code = [f"PUSHL {offset}"]
    else:
        code = ["PUSHFP" if context.in_subprogram else "PUSHGP", f"PUSHI {offset}", "PADD"]

    if subscripts:
        sub = subscripts[0]
        if isinstance(sub, SubscriptNode):
            lower_bounds = context.array_lower_bounds.get(key, [IntLiteralNode(1)])
            lower = lower_bounds[0].to_vm(context) if lower_bounds else "PUSHI 1"
            code.extend([sub.index.to_vm(context), lower, "SUB", "PADD"])
        else:
            context.error("Array sections are not supported in VM generation")
    return _vm_lines(*code)


def _vm_infer_type(context: Context, node: ASTNode) -> FortranType:
    if isinstance(node, IntLiteralNode):
        return FortranType.INTEGER
    if isinstance(node, RealLiteralNode):
        return FortranType.REAL
    if isinstance(node, StringLiteralNode):
        return FortranType.CHARACTER
    if isinstance(node, LogicalLiteralNode):
        return FortranType.LOGICAL
    if isinstance(node, VariableNode):
        sym = context.lookup(node.name)
        if sym:
            return sym.fort_type
    if isinstance(node, ArrayAccessNode):
        sym = context.lookup(node.name)
        if sym:
            return sym.fort_type
        if node.name.upper() in ("ABS", "SIGN", "MIN", "MAX"):
            return FortranType.INTEGER
        if node.name.upper() in ("FABS", "FSIGN", "FMIN", "FMAX", "LOG10", "SQRT", "SIN", "COS", "TAN", "EXP", "LOG"):
            return FortranType.REAL
    if isinstance(node, BinaryOpNode):
        t1 = _vm_infer_type(context, node.left)
        t2 = _vm_infer_type(context, node.right)
        if t1 == FortranType.REAL or t2 == FortranType.REAL:
            return FortranType.REAL
        return FortranType.INTEGER
    return FortranType.INTEGER


def _do_loop_to_vm(loop_control: Optional[ASTNode], body: BodyNode, context: Context, end_action: Optional[ASTNode] = None) -> str:
    if isinstance(loop_control, IterLoopControlNode):
        start_label = _vm_unique_label(context, "dostart")
        end_label = _vm_unique_label(context, "doend")
        code = [
            loop_control.start.to_vm(context),
            _vm_variable_store(context, loop_control.var),
            f"{start_label}:",
            _vm_variable_load(context, loop_control.var),
            loop_control.stop.to_vm(context),
            "INFEQ",
            f"JZ {end_label}",
            body.to_vm(context),
        ]
        if end_action:
            code.append(end_action.to_vm(context))
        code.extend([
            _vm_variable_load(context, loop_control.var),
            loop_control.step.to_vm(context) if loop_control.step else "PUSHI 1",
            "ADD",
            _vm_variable_store(context, loop_control.var),
            f"JUMP {start_label}",
            f"{end_label}:",
        ])
        return _vm_lines(*code)

    if isinstance(loop_control, WhileLoopControlNode):
        start_label = _vm_unique_label(context, "whilestart")
        end_label = _vm_unique_label(context, "whileend")
        return _vm_lines(
            f"{start_label}:",
            loop_control.condition.to_vm(context),
            f"JZ {end_label}",
            body.to_vm(context),
            f"JUMP {start_label}",
            f"{end_label}:",
        )

    return body.to_vm(context)
