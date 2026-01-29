from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class TwinNode:
    id: str
    file: str
    kind: str              # module/class/function/method
    name: str
    parent: Optional[str] = None
    lineno: Optional[int] = None
    complexity: int = 1
    docstring: bool = False
    tags: List[str] = field(default_factory=list)


@dataclass
class TwinEdge:
    source: str
    target: str
    relation: str          # calls/instantiates/depends_on/imports


@dataclass
class Finding:
    agent: str
    severity: str          # INFO/LOW/MEDIUM/HIGH/CRITICAL
    title: str
    detail: str
    node_id: Optional[str] = None
