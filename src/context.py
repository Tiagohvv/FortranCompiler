"""
context.py
==========
Contexto semântico (tabela de símbolos) para o subconjunto de Fortran 90.
 
Organização:
  - Symbol          — entrada individual na tabela de símbolos
  - Scope           — âmbito (programa, subroutine, function) com a sua tabela local
  - Context         — pilha de âmbitos; interface principal do compilador
"""
 
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any, Dict, List, Optional
 
 
# ─────────────────────────────────────────────────────────────
# Enumerações
# ─────────────────────────────────────────────────────────────
 
class SymbolKind(Enum):
    VARIABLE   = auto()
    ARRAY      = auto()
    PARAMETER  = auto()   
    FUNCTION   = auto()
    SUBROUTINE = auto()
 
 
class FortranType(Enum):
    INTEGER          = 'INTEGER'
    REAL             = 'REAL'
    DOUBLEPRECISION = 'DOUBLEPRECISION'
    LOGICAL          = 'LOGICAL'
    CHARACTER        = 'CHARACTER'
    UNKNOWN          = 'UNKNOWN'
 
    @staticmethod
    def from_str(name: str) -> "FortranType":
        mapping = {
            'INTEGER': FortranType.INTEGER,
            'REAL': FortranType.REAL,
            'DOUBLEPRECISION': FortranType.DOUBLEPRECISION,
            'LOGICAL': FortranType.LOGICAL,
            'CHARACTER': FortranType.CHARACTER,
        }
        return mapping.get(name.upper(), FortranType.UNKNOWN)
 
 
class IntentKind(Enum):
    IN    = 'IN'
    OUT   = 'OUT'
    INOUT = 'INOUT'
    NONE  = 'NONE'
 
 
class ScopeKind(Enum):
    PROGRAM    = auto()
    SUBROUTINE = auto()
    FUNCTION   = auto()
 
 
# ─────────────────────────────────────────────────────────────
# Símbolo
# ─────────────────────────────────────────────────────────────
 
@dataclass
class ArrayDimension:
    """Dimensão de um array: lower..upper (None = assumido / *)."""
    lower: Optional[Any] = None   # expressão ou inteiro
    upper: Optional[Any] = None   # expressão, inteiro ou '*'
 
    def __str__(self) -> str:
        lo = str(self.lower) if self.lower is not None else '1'
        hi = str(self.upper) if self.upper is not None else '*'
        return f"{lo}:{hi}"
 
 
@dataclass
class Symbol:
    """
    Entrada na tabela de símbolos.
 
    Campos:
      name       — nome do símbolo (maiúsculas, normalizado)
      kind       — tipo de símbolo (SymbolKind)
      fort_type  — tipo Fortran (FortranType)
      dims       — dimensões se for array; lista vazia para escalares
      intent     — intent do parâmetro (subroutine/function)
      value      — valor inicial (PARAMETER ou inicialização)
      param_list — lista de parâmetros (FUNCTION / SUBROUTINE)
      return_type— tipo de retorno (apenas FUNCTION)
      recursive  — True se RECURSIVE
      declared_at— número de linha da declaração
    """
    name:        str
    kind:        SymbolKind
    fort_type:   FortranType            = FortranType.UNKNOWN
    dims:        List[ArrayDimension]   = field(default_factory=list)
    intent:      IntentKind             = IntentKind.NONE
    value:       Optional[Any]          = None
    param_list:  List[str]              = field(default_factory=list)
    return_type: Optional[FortranType]  = None
    recursive:   bool                   = False
    declared_at: Optional[int]          = None
 
    def is_array(self) -> bool:
        return bool(self.dims)
 
    def __str__(self) -> str:
        parts = [f"{self.kind.name} {self.fort_type.value} {self.name}"]
        if self.dims:
            dims_str = ', '.join(str(d) for d in self.dims)
            parts.append(f"({dims_str})")
        if self.intent != IntentKind.NONE:
            parts.append(f"INTENT({self.intent.value})")
        if self.value is not None:
            parts.append(f"= {self.value}")
        return ' '.join(parts)
 
 
# ─────────────────────────────────────────────────────────────
# Âmbito (Scope)
# ─────────────────────────────────────────────────────────────
 
class Scope:
    """
    Um âmbito léxico (programa principal, subroutine ou function).
 
    Atributos:
      name       — nome do âmbito
      kind       — ScopeKind
      symbols    — tabela de símbolos local {nome_upper: Symbol}
      implicit_none — True se IMPLICIT NONE estiver activo
      parent     — âmbito pai (None para o âmbito de topo)
    """
 
    def __init__(
        self,
        name: str,
        kind: ScopeKind,
        parent: Optional["Scope"] = None,
    ) -> None:
        self.name: str = name
        self.kind: ScopeKind = kind
        self.symbols: Dict[str, Symbol] = {}
        self.implicit_none: bool = False
        self.parent: Optional["Scope"] = parent
        self._errors: List[str] = []
 
    # ── inserção ──────────────────────────────────────────────
 
    def declare(self, symbol: Symbol) -> None:
        """
        Declara um símbolo neste âmbito.
        Levanta NameError se já existe.
        """
        key = symbol.name.upper()
        if key in self.symbols:
            raise NameError(
                f"Símbolo '{symbol.name}' já declarado neste âmbito "
                f"('{self.name}', linha {self.symbols[key].declared_at})."
            )
        self.symbols[key] = symbol
 
    # ── consulta ──────────────────────────────────────────────
 
    def lookup_local(self, name: str) -> Optional[Symbol]:
        """Procura apenas neste âmbito."""
        return self.symbols.get(name.upper())
 
    def lookup(self, name: str) -> Optional[Symbol]:
        """Procura neste âmbito e nos âmbitos pai."""
        sym = self.lookup_local(name)
        if sym is not None:
            return sym
        if self.parent is not None:
            return self.parent.lookup(name)
        return None
 
    # ── implicit typing ───────────────────────────────────────
 
    def implicit_type(self, name: str) -> FortranType:
        """
        Tipo implícito pelo nome (regra I-N de Fortran).
        Apenas aplicável se implicit_none = False.
        """
        if self.implicit_none:
            return FortranType.UNKNOWN
        first = name[0].upper()
        if first in 'IJKLMN':
            return FortranType.INTEGER
        return FortranType.REAL
 
    # ── utilitários ───────────────────────────────────────────
 
    def all_symbols(self) -> List[Symbol]:
        return list(self.symbols.values())
 
    def dump(self, indent: int = 0) -> str:
        pad = "  " * indent
        lines = [f"{pad}Scope({self.kind.name}, name='{self.name}'"
                 f", implicit_none={self.implicit_none})"]
        for sym in self.symbols.values():
            lines.append(f"{pad}  {sym}")
        return "\n".join(lines)
 
    def __repr__(self) -> str:
        return f"Scope(kind={self.kind.name}, name='{self.name}', symbols={list(self.symbols.keys())})"
 
 
# ─────────────────────────────────────────────────────────────
# Context — pilha de âmbitos
# ─────────────────────────────────────────────────────────────
 
class Context:
    """
    Pilha de âmbitos léxicos.
 
    Interface principal:
      enter_scope(name, kind)    — empurra novo âmbito
      exit_scope()               — remove o âmbito actual
      declare(symbol)            — declara no âmbito actual
      lookup(name)               — procura da folha até à raiz
      set_implicit_none()        — activa IMPLICIT NONE no âmbito actual
      current_scope              — âmbito do topo
 
    Erros semânticos são acumulados em self.errors (lista de strings)
    para que o compilador possa reportar todos de uma vez.
    """
 
    def __init__(self) -> None:
        self._stack: List[Scope] = []
        self.errors: List[str] = []
        self.symbol_offsets: Dict[str, int] = {}
        self.array_storage: Dict[str, str] = {}
        self.array_lower_bounds: Dict[str, List[Any]] = {}
        self.next_offset: int = 0
        self.in_subprogram: bool = False
        self.label_count: int = 0
 
    # ── gestão de âmbitos ─────────────────────────────────────
 
    def enter_scope(self, name: str, kind: ScopeKind) -> Scope:
        """Cria e empurra um novo âmbito."""
        parent = self._stack[-1] if self._stack else None
        scope = Scope(name=name, kind=kind, parent=parent)
        self._stack.append(scope)
        return scope
 
    def exit_scope(self) -> Scope:
        """Remove e devolve o âmbito do topo."""
        if not self._stack:
            raise RuntimeError("Tentativa de sair de um âmbito vazio.")
        return self._stack.pop()
 
    @property
    def current_scope(self) -> Scope:
        if not self._stack:
            raise RuntimeError("Não há âmbito activo.")
        return self._stack[-1]
 
    @property
    def depth(self) -> int:
        return len(self._stack)
 
    # ── declaração e consulta ─────────────────────────────────
 
    def declare(self, symbol: Symbol) -> bool:
        """
        Declara no âmbito actual.
        Em caso de erro regista em self.errors e devolve False.
        """
        try:
            self.current_scope.declare(symbol)
            return True
        except NameError as e:
            self.errors.append(str(e))
            return False
 
    def lookup(self, name: str) -> Optional[Symbol]:
        """Procura a partir do âmbito actual."""
        if not self._stack:
            return None
        return self.current_scope.lookup(name)
 
    def lookup_local(self, name: str) -> Optional[Symbol]:
        """Procura apenas no âmbito actual."""
        if not self._stack:
            return None
        return self.current_scope.lookup_local(name)
 
    # ── IMPLICIT NONE ─────────────────────────────────────────
 
    def set_implicit_none(self) -> None:
        self.current_scope.implicit_none = True
 
    def is_implicit_none(self) -> bool:
        return self.current_scope.implicit_none
 
    # ── tipo implícito ────────────────────────────────────────
 
    def resolve_type(self, name: str, explicit_type: Optional[FortranType] = None) -> FortranType:
        """
        Resolve o tipo de uma variável:
          1. Se foi declarada explicitamente, usa esse tipo.
          2. Se IMPLICIT NONE, regista erro e devolve UNKNOWN.
          3. Caso contrário aplica a regra I-N.
        """
        if explicit_type is not None:
            return explicit_type
        sym = self.lookup(name)
        if sym is not None:
            return sym.fort_type
        if self.current_scope.implicit_none:
            self.errors.append(
                f"Variável '{name}' usada sem declaração explícita "
                f"e IMPLICIT NONE está activo no âmbito '{self.current_scope.name}'."
            )
            return FortranType.UNKNOWN
        return self.current_scope.implicit_type(name)
 
    # ── utilitários de relatório ──────────────────────────────
 
    def error(self, msg: str) -> None:
        """Regista um erro semântico."""
        self.errors.append(msg)
 
    def has_errors(self) -> bool:
        return bool(self.errors)
 
    def dump(self) -> str:
        """Representação textual de toda a pilha de âmbitos."""
        if not self._stack:
            return "<Contexto vazio>"
        lines = ["=== Context dump ==="]
        for i, scope in enumerate(self._stack):
            lines.append(scope.dump(indent=i))
        if self.errors:
            lines.append("--- Erros ---")
            lines.extend(f"  {e}" for e in self.errors)
        return "\n".join(lines)
 
    def __repr__(self) -> str:
        scopes = " > ".join(f"{s.kind.name}({s.name})" for s in self._stack)
        return f"Context([{scopes}], errors={len(self.errors)})"
 
 
# ─────────────────────────────────────────────────────────────
# Fábrica de símbolos — helpers para o parser/visitor
# ─────────────────────────────────────────────────────────────
 
def make_variable(
    name: str,
    fort_type: FortranType,
    declared_at: Optional[int] = None,
) -> Symbol:
    return Symbol(name=name, kind=SymbolKind.VARIABLE,
                  fort_type=fort_type, declared_at=declared_at)
 
 
def make_array(
    name: str,
    fort_type: FortranType,
    dims: List[ArrayDimension],
    declared_at: Optional[int] = None,
) -> Symbol:
    return Symbol(name=name, kind=SymbolKind.ARRAY,
                  fort_type=fort_type, dims=dims, declared_at=declared_at)
 
 
def make_parameter(
    name: str,
    fort_type: FortranType,
    value: Any,
    declared_at: Optional[int] = None,
) -> Symbol:
    return Symbol(name=name, kind=SymbolKind.PARAMETER,
                  fort_type=fort_type, value=value, declared_at=declared_at)
 
 
def make_subroutine(
    name: str,
    param_list: List[str],
    recursive: bool = False,
    declared_at: Optional[int] = None,
) -> Symbol:
    return Symbol(name=name, kind=SymbolKind.SUBROUTINE,
                  param_list=param_list, recursive=recursive,
                  declared_at=declared_at)
 
 
def make_function(
    name: str,
    return_type: FortranType,
    param_list: List[str],
    recursive: bool = False,
    declared_at: Optional[int] = None,
) -> Symbol:
    return Symbol(name=name, kind=SymbolKind.FUNCTION,
                  fort_type=return_type, return_type=return_type,
                  param_list=param_list, recursive=recursive,
                  declared_at=declared_at)
 
