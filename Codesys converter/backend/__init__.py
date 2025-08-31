"""
Backend per la conversione di progetti Codesys in XML.
Questo modulo può essere utilizzato indipendentemente dall'interfaccia grafica.
"""

from .converter_service import CodesysConverterService
from .codesys_parser import CodesysParser
from .xml_exporter import XMLExporter
from .models import POUData, ConfigurationData, VariableData, ProjectData

__all__ = [
    'CodesysConverterService',
    'CodesysParser', 
    'XMLExporter',
    'POUData',
    'ConfigurationData',
    'VariableData',
    'ProjectData'
] 