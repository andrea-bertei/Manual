"""
Modelli dati per rappresentare le strutture dei progetti Codesys.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from enum import Enum


class POUType(Enum):
    """Tipi di Program Organization Unit in Codesys."""
    PROGRAM = "Program"
    FUNCTION = "Function"
    FUNCTION_BLOCK = "FunctionBlock"
    METHOD = "Method"
    PROPERTY = "Property"
    ACTION = "Action"


class VariableType(Enum):
    """Tipi di variabili Codesys."""
    LOCAL = "Local"
    INPUT = "Input"
    OUTPUT = "Output"
    IN_OUT = "InOut"
    GLOBAL = "Global"
    CONSTANT = "Constant"


@dataclass
class VariableData:
    """Rappresenta una variabile Codesys."""
    name: str
    data_type: str
    variable_type: VariableType
    initial_value: Optional[str] = None
    comment: Optional[str] = None
    address: Optional[str] = None
    attributes: Dict[str, Any] = field(default_factory=dict)


@dataclass
class POUData:
    """Rappresenta un Program Organization Unit (POU) Codesys."""
    name: str
    pou_type: POUType
    language: str  # ST, FBD, LD, IL, SFC
    code: str
    variables: List[VariableData] = field(default_factory=list)
    comment: Optional[str] = None
    attributes: Dict[str, Any] = field(default_factory=dict)
    
    def get_variables_by_type(self, var_type: VariableType) -> List[VariableData]:
        """Restituisce le variabili di un tipo specifico."""
        return [var for var in self.variables if var.variable_type == var_type]


@dataclass
class IOConfigurationData:
    """Rappresenta una configurazione I/O."""
    name: str
    device_type: str
    address: str
    parameters: Dict[str, Any] = field(default_factory=dict)
    channels: List[Dict[str, Any]] = field(default_factory=list)
    comment: Optional[str] = None


@dataclass
class TaskData:
    """Rappresenta un task di sistema."""
    name: str
    priority: int
    interval: Optional[str] = None
    programs: List[str] = field(default_factory=list)
    comment: Optional[str] = None


@dataclass
class ConfigurationData:
    """Rappresenta una configurazione di progetto."""
    name: str
    io_configurations: List[IOConfigurationData] = field(default_factory=list)
    tasks: List[TaskData] = field(default_factory=list)
    global_variables: List[VariableData] = field(default_factory=list)
    attributes: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ProjectData:
    """Rappresenta un progetto Codesys completo."""
    name: str
    version: str
    target_system: str
    pous: List[POUData] = field(default_factory=list)
    configurations: List[ConfigurationData] = field(default_factory=list)
    global_variables: List[VariableData] = field(default_factory=list)
    libraries: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def get_pous_by_type(self, pou_type: POUType) -> List[POUData]:
        """Restituisce i POU di un tipo specifico."""
        return [pou for pou in self.pous if pou.pou_type == pou_type]
    
    def get_pou_by_name(self, name: str) -> Optional[POUData]:
        """Trova un POU per nome."""
        for pou in self.pous:
            if pou.name == name:
                return pou
        return None 