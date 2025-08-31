"""
Esportatore XML per progetti Codesys.
Converte i dati strutturati del progetto in formato XML.
"""

import xml.etree.ElementTree as ET
from xml.dom import minidom
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime

from .models import (
    ProjectData, POUData, ConfigurationData, VariableData, 
    IOConfigurationData, TaskData, POUType, VariableType
)


class XMLExporter:
    """Esportatore XML per progetti Codesys."""
    
    def __init__(self):
        self.namespace = "http://www.3s-software.com/plcopenxml/codesys"
        self.indent_size = 2
    
    def export_project(self, project_data: ProjectData, output_path: str, 
                      export_options: Optional[Dict[str, bool]] = None) -> bool:
        """
        Esporta un progetto Codesys in formato XML.
        
        Args:
            project_data: Dati del progetto da esportare
            output_path: Percorso del file XML di output
            export_options: Opzioni di esportazione
            
        Returns:
            bool: True se l'esportazione è riuscita
        """
        if export_options is None:
            export_options = {
                'include_pous': True,
                'include_configurations': True,
                'include_global_variables': True,
                'include_libraries': True,
                'include_metadata': True,
                'format_output': True
            }
        
        try:
            # Crea l'elemento root
            root = self._create_root_element(project_data)
            
            # Aggiungi sezioni del progetto
            if export_options.get('include_metadata', True):
                self._add_project_info(root, project_data)
            
            if export_options.get('include_libraries', True):
                self._add_libraries(root, project_data)
            
            if export_options.get('include_global_variables', True):
                self._add_global_variables(root, project_data)
            
            if export_options.get('include_pous', True):
                self._add_pous(root, project_data)
            
            if export_options.get('include_configurations', True):
                self._add_configurations(root, project_data)
            
            # Scrivi il file XML
            tree = ET.ElementTree(root)
            
            if export_options.get('format_output', True):
                self._write_formatted_xml(tree, output_path)
            else:
                tree.write(output_path, encoding='utf-8', xml_declaration=True)
            
            return True
            
        except Exception as e:
            print(f"Errore durante l'esportazione XML: {e}")
            return False
    
    def export_pous_only(self, project_data: ProjectData, output_path: str) -> bool:
        """Esporta solo i POU in formato XML."""
        export_options = {
            'include_pous': True,
            'include_configurations': False,
            'include_global_variables': False,
            'include_libraries': False,
            'include_metadata': True,
            'format_output': True
        }
        return self.export_project(project_data, output_path, export_options)
    
    def export_configurations_only(self, project_data: ProjectData, output_path: str) -> bool:
        """Esporta solo le configurazioni in formato XML."""
        export_options = {
            'include_pous': False,
            'include_configurations': True,
            'include_global_variables': True,
            'include_libraries': False,
            'include_metadata': True,
            'format_output': True
        }
        return self.export_project(project_data, output_path, export_options)
    
    def _create_root_element(self, project_data: ProjectData) -> ET.Element:
        """Crea l'elemento root del documento XML."""
        root = ET.Element("CodesysProject")
        root.set("xmlns", self.namespace)
        root.set("Name", project_data.name)
        root.set("Version", project_data.version)
        root.set("TargetSystem", project_data.target_system)
        root.set("ExportedAt", datetime.now().isoformat())
        
        return root
    
    def _add_project_info(self, root: ET.Element, project_data: ProjectData):
        """Aggiunge le informazioni del progetto."""
        info_element = ET.SubElement(root, "ProjectInformation")
        
        # Informazioni di base
        ET.SubElement(info_element, "Name").text = project_data.name
        ET.SubElement(info_element, "Version").text = project_data.version
        ET.SubElement(info_element, "TargetSystem").text = project_data.target_system
        
        # Aggiungi metadati
        if project_data.metadata:
            metadata_element = ET.SubElement(info_element, "Metadata")
            for key, value in project_data.metadata.items():
                meta_item = ET.SubElement(metadata_element, "Item")
                meta_item.set("Key", str(key))
                meta_item.text = str(value)
    
    def _add_libraries(self, root: ET.Element, project_data: ProjectData):
        """Aggiunge le librerie utilizzate."""
        if not project_data.libraries:
            return
        
        libraries_element = ET.SubElement(root, "Libraries")
        
        for library in project_data.libraries:
            lib_element = ET.SubElement(libraries_element, "Library")
            lib_element.set("Name", library)
    
    def _add_global_variables(self, root: ET.Element, project_data: ProjectData):
        """Aggiunge le variabili globali."""
        if not project_data.global_variables:
            return
        
        global_vars_element = ET.SubElement(root, "GlobalVariables")
        
        for variable in project_data.global_variables:
            self._add_variable_element(global_vars_element, variable)
    
    def _add_pous(self, root: ET.Element, project_data: ProjectData):
        """Aggiunge tutti i POU del progetto."""
        if not project_data.pous:
            return
        
        pous_element = ET.SubElement(root, "POUs")
        
        for pou in project_data.pous:
            self._add_pou_element(pous_element, pou)
    
    def _add_pou_element(self, parent: ET.Element, pou: POUData):
        """Aggiunge un singolo POU."""
        pou_element = ET.SubElement(parent, "POU")
        pou_element.set("Name", pou.name)
        pou_element.set("Type", pou.pou_type.value)
        pou_element.set("Language", pou.language)
        
        # Aggiungi attributi aggiuntivi
        for key, value in pou.attributes.items():
            if key not in ['Name', 'Type', 'Language']:
                pou_element.set(key, str(value))
        
        # Aggiungi commento se presente
        if pou.comment:
            comment_element = ET.SubElement(pou_element, "Comment")
            comment_element.text = pou.comment
        
        # Aggiungi interfaccia (variabili)
        if pou.variables:
            interface_element = ET.SubElement(pou_element, "Interface")
            self._add_pou_variables(interface_element, pou.variables)
        
        # Aggiungi implementazione (codice)
        if pou.code:
            impl_element = ET.SubElement(pou_element, "Implementation")
            code_element = ET.SubElement(impl_element, pou.language)
            code_element.text = pou.code
    
    def _add_pou_variables(self, interface_element: ET.Element, variables: list):
        """Aggiunge le variabili di un POU."""
        # Raggruppa variabili per tipo
        var_groups = {
            VariableType.INPUT: [],
            VariableType.OUTPUT: [],
            VariableType.LOCAL: [],
            VariableType.IN_OUT: []
        }
        
        for var in variables:
            if var.variable_type in var_groups:
                var_groups[var.variable_type].append(var)
        
        # Crea sezioni per ogni tipo di variabile
        for var_type, var_list in var_groups.items():
            if not var_list:
                continue
            
            section_name = self._get_variable_section_name(var_type)
            section_element = ET.SubElement(interface_element, section_name)
            
            for variable in var_list:
                self._add_variable_element(section_element, variable)
    
    def _get_variable_section_name(self, var_type: VariableType) -> str:
        """Restituisce il nome della sezione per un tipo di variabile."""
        mapping = {
            VariableType.INPUT: "InputVars",
            VariableType.OUTPUT: "OutputVars",
            VariableType.LOCAL: "LocalVars",
            VariableType.IN_OUT: "InOutVars"
        }
        return mapping.get(var_type, "LocalVars")
    
    def _add_variable_element(self, parent: ET.Element, variable: VariableData):
        """Aggiunge una variabile al documento XML."""
        var_element = ET.SubElement(parent, "Variable")
        var_element.set("Name", variable.name)
        
        if variable.address:
            var_element.set("Address", variable.address)
        
        # Aggiungi tipo di dato
        type_element = ET.SubElement(var_element, "Type")
        data_type_element = ET.SubElement(type_element, variable.data_type)
        
        # Aggiungi valore iniziale se presente
        if variable.initial_value:
            init_element = ET.SubElement(var_element, "InitialValue")
            init_element.text = variable.initial_value
        
        # Aggiungi commento se presente
        if variable.comment:
            comment_element = ET.SubElement(var_element, "Comment")
            comment_element.text = variable.comment
        
        # Aggiungi attributi aggiuntivi
        for key, value in variable.attributes.items():
            if key not in ['Name', 'Address']:
                var_element.set(key, str(value))
    
    def _add_configurations(self, root: ET.Element, project_data: ProjectData):
        """Aggiunge le configurazioni del progetto."""
        if not project_data.configurations:
            return
        
        configs_element = ET.SubElement(root, "Configurations")
        
        for config in project_data.configurations:
            self._add_configuration_element(configs_element, config)
    
    def _add_configuration_element(self, parent: ET.Element, config: ConfigurationData):
        """Aggiunge una configurazione."""
        config_element = ET.SubElement(parent, "Configuration")
        config_element.set("Name", config.name)
        
        # Aggiungi attributi aggiuntivi
        for key, value in config.attributes.items():
            if key != 'Name':
                config_element.set(key, str(value))
        
        # Aggiungi variabili globali della configurazione
        if config.global_variables:
            global_vars_element = ET.SubElement(config_element, "GlobalVariables")
            for variable in config.global_variables:
                self._add_variable_element(global_vars_element, variable)
        
        # Aggiungi configurazioni I/O
        if config.io_configurations:
            io_element = ET.SubElement(config_element, "IOConfiguration")
            for io_config in config.io_configurations:
                self._add_io_configuration(io_element, io_config)
        
        # Aggiungi task
        if config.tasks:
            tasks_element = ET.SubElement(config_element, "Tasks")
            for task in config.tasks:
                self._add_task_element(tasks_element, task)
    
    def _add_io_configuration(self, parent: ET.Element, io_config: IOConfigurationData):
        """Aggiunge una configurazione I/O."""
        device_element = ET.SubElement(parent, "Device")
        device_element.set("Name", io_config.name)
        device_element.set("Type", io_config.device_type)
        device_element.set("Address", io_config.address)
        
        # Aggiungi commento se presente
        if io_config.comment:
            comment_element = ET.SubElement(device_element, "Comment")
            comment_element.text = io_config.comment
        
        # Aggiungi parametri
        if io_config.parameters:
            params_element = ET.SubElement(device_element, "Parameters")
            for param_name, param_value in io_config.parameters.items():
                param_element = ET.SubElement(params_element, "Parameter")
                param_element.set("Name", param_name)
                param_element.set("Value", str(param_value))
        
        # Aggiungi canali
        if io_config.channels:
            channels_element = ET.SubElement(device_element, "Channels")
            for channel in io_config.channels:
                channel_element = ET.SubElement(channels_element, "Channel")
                for key, value in channel.items():
                    channel_element.set(key, str(value))
    
    def _add_task_element(self, parent: ET.Element, task: TaskData):
        """Aggiunge un task."""
        task_element = ET.SubElement(parent, "Task")
        task_element.set("Name", task.name)
        task_element.set("Priority", str(task.priority))
        
        if task.interval:
            task_element.set("Interval", task.interval)
        
        # Aggiungi commento se presente
        if task.comment:
            comment_element = ET.SubElement(task_element, "Comment")
            comment_element.text = task.comment
        
        # Aggiungi programmi associati
        if task.programs:
            programs_element = ET.SubElement(task_element, "Programs")
            for program_name in task.programs:
                program_element = ET.SubElement(programs_element, "ProgramCall")
                program_element.set("Name", program_name)
    
    def _write_formatted_xml(self, tree: ET.ElementTree, output_path: str):
        """Scrive il file XML con formattazione."""
        # Converti in stringa
        rough_string = ET.tostring(tree.getroot(), encoding='utf-8')
        
        # Formatta con minidom
        reparsed = minidom.parseString(rough_string)
        formatted_string = reparsed.toprettyxml(indent=' ' * self.indent_size, encoding='utf-8')
        
        # Scrivi il file
        with open(output_path, 'wb') as f:
            f.write(formatted_string)
    
    def create_export_summary(self, project_data: ProjectData) -> Dict[str, Any]:
        """Crea un riassunto dei dati che verranno esportati."""
        summary = {
            'project_name': project_data.name,
            'project_version': project_data.version,
            'target_system': project_data.target_system,
            'total_pous': len(project_data.pous),
            'pou_breakdown': {},
            'total_configurations': len(project_data.configurations),
            'total_global_variables': len(project_data.global_variables),
            'total_libraries': len(project_data.libraries),
            'has_metadata': bool(project_data.metadata)
        }
        
        # Breakdown dei POU per tipo
        for pou_type in POUType:
            count = len([pou for pou in project_data.pous if pou.pou_type == pou_type])
            if count > 0:
                summary['pou_breakdown'][pou_type.value] = count
        
        return summary 