"""
Parser per progetti Codesys.
Estrae POU, configurazioni, variabili e altri elementi dai file di progetto.
"""

import os
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import List, Dict, Optional, Any
import re
import tempfile

from .models import (
    ProjectData, POUData, ConfigurationData, VariableData, IOConfigurationData,
    TaskData, POUType, VariableType
)


class CodesysParser:
    """Parser per progetti Codesys."""
    
    def __init__(self):
        self.supported_extensions = ['.project', '.pro', '.xml']
        self.namespace_map = {
            'codesys': 'http://www.3s-software.com/plcopenxml/codesys',
            'tc': 'http://www.3s-software.com/plcopenxml/tc6_xml'
        }
    
    def _is_xml_file(self, file_path: Path) -> bool:
        """Controlla se il file è un XML valido."""
        try:
            # Leggi i primi 1024 bytes per controllare
            with open(file_path, 'rb') as f:
                header = f.read(1024)
            
            # Controlla se inizia con BOM o XML declaration
            if header.startswith(b'\xef\xbb\xbf'):  # UTF-8 BOM
                header = header[3:]
            elif header.startswith(b'\xff\xfe') or header.startswith(b'\xfe\xff'):  # UTF-16 BOM
                return False  # Per ora non supportiamo UTF-16
            
            # Controlla se inizia come XML
            header_str = header.decode('utf-8', errors='ignore').strip()
            return (header_str.startswith('<?xml') or 
                   header_str.startswith('<Project') or 
                   header_str.startswith('<project') or
                   '<' in header_str[:100])  # Almeno qualche tag XML nei primi 100 char
        
        except Exception:
            return False
    
    def _try_convert_with_api(self, project_path: Path) -> Optional[str]:
        """Prova a convertire un file binario usando le API di Codesys."""
        try:
            from .codesys_api_client import CodesysAPIManager
            import tempfile
            
            # Crea un file temporaneo per l'XML
            with tempfile.NamedTemporaryFile(suffix='.xml', delete=False) as temp_file:
                temp_xml_path = temp_file.name
            
            print(f"🔄 Tentativo conversione con API Codesys: {project_path.name}")
            
            # Usa le API per convertire
            with CodesysAPIManager() as api_manager:
                if api_manager.is_connected():
                    success = api_manager.convert_project(str(project_path), temp_xml_path)
                    if success and Path(temp_xml_path).exists():
                        print(f"✅ Conversione API riuscita: {temp_xml_path}")
                        return temp_xml_path
                    else:
                        print("❌ Conversione API fallita")
                else:
                    print("❌ Impossibile connettersi alle API Codesys")
            
            # Cleanup se fallita
            if Path(temp_xml_path).exists():
                Path(temp_xml_path).unlink()
            
            return None
            
        except ImportError:
            print("⚠️ API Codesys non disponibili (pywin32 non installato)")
            return None
        except Exception as e:
            print(f"❌ Errore nella conversione API: {e}")
            return None
    
    def parse_project(self, project_path: str) -> ProjectData:
        """
        Analizza un progetto Codesys e restituisce i dati strutturati.
        
        Args:
            project_path: Percorso al file di progetto Codesys
            
        Returns:
            ProjectData: Dati del progetto analizzato
            
        Raises:
            FileNotFoundError: Se il file non esiste
            ValueError: Se il formato del file non è supportato
        """
        project_path = Path(project_path)
        
        if not project_path.exists():
            raise FileNotFoundError(f"File di progetto non trovato: {project_path}")
        
        if project_path.suffix.lower() not in self.supported_extensions:
            raise ValueError(f"Formato file non supportato: {project_path.suffix}")
        
        # Prima controlla se il file è binario o XML
        if not self._is_xml_file(project_path):
            # Prova a usare le API di Codesys se disponibili
            xml_file = self._try_convert_with_api(project_path)
            if xml_file:
                # Se la conversione API è riuscita, usa il file XML convertito
                return self._parse_codesys_project(Path(xml_file))
            else:
                raise ValueError(f"Il file {project_path.name} sembra essere un file binario di Codesys. "
                               f"Per convertire questo tipo di file:\n"
                               f"1. Installa 'pywin32' (pip install pywin32)\n"
                               f"2. Assicurati che Codesys sia installato\n"
                               f"3. Il convertitore userà automaticamente le API Codesys\n"
                               f"OPPURE esportalo manualmente in XML da Codesys IDE.")
        
        # Determina il tipo di progetto e analizza di conseguenza
        if project_path.suffix.lower() == '.project':
            return self._parse_codesys_project(project_path)
        elif project_path.suffix.lower() in ['.pro', '.xml']:
            return self._parse_xml_project(project_path)
        else:
            raise ValueError(f"Tipo di progetto non riconosciuto: {project_path}")
    
    def _parse_codesys_project(self, project_path: Path) -> ProjectData:
        """Analizza un file .project di Codesys."""
        try:
            tree = ET.parse(project_path)
            root = tree.getroot()
            
            # Estrai informazioni di base del progetto
            project_name = self._extract_project_name(root, project_path.stem)
            version = self._extract_project_version(root)
            target_system = self._extract_target_system(root)
            
            # Crea oggetto progetto
            project_data = ProjectData(
                name=project_name,
                version=version,
                target_system=target_system,
                metadata=self._extract_metadata(root)
            )
            
            # Estrai POU
            project_data.pous = self._extract_pous(root, project_path.parent)
            
            # Estrai configurazioni
            project_data.configurations = self._extract_configurations(root)
            
            # Estrai variabili globali
            project_data.global_variables = self._extract_global_variables(root)
            
            # Estrai librerie
            project_data.libraries = self._extract_libraries(root)
            
            return project_data
            
        except ET.ParseError as e:
            raise ValueError(f"Il file {project_path.name} non è un XML valido o è corrotto.\n"
                           f"Se è un file .project binario di Codesys:\n"
                           f"1. Installa 'pywin32': pip install pywin32\n"
                           f"2. Installa Codesys Development System\n"
                           f"3. Il convertitore userà automaticamente le API\n"
                           f"OPPURE esporta manualmente in XML da Codesys IDE.\n"
                           f"Errore tecnico: {e}")
    
    def _parse_xml_project(self, project_path: Path) -> ProjectData:
        """Analizza un file XML generico di progetto."""
        # Implementazione semplificata per XML generici
        return self._parse_codesys_project(project_path)
    
    def _extract_project_name(self, root: ET.Element, default_name: str) -> str:
        """Estrae il nome del progetto."""
        # Prima controlla se il root stesso ha l'attributo Name
        if root.get('Name'):
            return root.get('Name')
        
        # Cerca nelle informazioni del progetto
        name_element = root.find('.//ProjectInformation/Name')
        if name_element is not None and name_element.text:
            return name_element.text.strip()
        
        return default_name
    
    def _extract_project_version(self, root: ET.Element) -> str:
        """Estrae la versione del progetto."""
        # Prima controlla se il root stesso ha l'attributo Version
        if root.get('Version'):
            return root.get('Version')
        
        # Cerca nelle informazioni del progetto
        version_element = root.find('.//ProjectInformation/Version')
        if version_element is not None and version_element.text:
            return version_element.text.strip()
        
        return "1.0.0"
    
    def _extract_target_system(self, root: ET.Element) -> str:
        """Estrae il sistema target."""
        # Cerca nelle configurazioni
        device_element = root.find('.//Device')
        if device_element is not None and device_element.get('Name'):
            return device_element.get('Name')
        
        # Cerca target generico
        target_element = root.find('.//Target')
        if target_element is not None and target_element.text:
            return target_element.text.strip()
        
        return "Generic"
    
    def _extract_metadata(self, root: ET.Element) -> Dict[str, Any]:
        """Estrae metadati del progetto."""
        metadata = {}
        
        # Cerca informazioni di progetto
        project_info = root.find('.//ProjectInformation')
        if project_info is not None:
            for child in project_info:
                if child.text and child.text.strip():
                    metadata[child.tag] = child.text.strip()
        
        # Aggiungi attributi del root
        metadata.update(root.attrib)
        
        return metadata
    
    def _extract_pous(self, root: ET.Element, project_dir: Path) -> List[POUData]:
        """Estrae tutti i POU del progetto."""
        pous = []
        
        # Cerca POU nel file principale
        pou_elements = root.findall('.//POU')
        for pou_element in pou_elements:
            pou = self._parse_pou_element(pou_element)
            if pou:
                pous.append(pou)
        
        # Cerca POU in file separati
        pous.extend(self._find_external_pous(project_dir))
        
        return pous
    
    def _parse_pou_element(self, element: ET.Element) -> Optional[POUData]:
        """Analizza un elemento POU."""
        name = element.get('Name')
        if not name:
            return None
        
        # Determina il tipo di POU
        pou_type_str = element.get('PouType', 'Program')
        try:
            pou_type = POUType(pou_type_str)
        except ValueError:
            pou_type = POUType.PROGRAM
        
        # Estrai il linguaggio
        language = self._extract_language(element)
        
        # Estrai il codice
        code = self._extract_code(element)
        
        # Estrai le variabili
        variables = self._extract_pou_variables(element)
        
        # Estrai commenti
        comment = self._extract_comment(element)
        
        return POUData(
            name=name,
            pou_type=pou_type,
            language=language,
            code=code,
            variables=variables,
            comment=comment,
            attributes=element.attrib
        )
    
    def _extract_language(self, element: ET.Element) -> str:
        """Estrae il linguaggio di programmazione del POU."""
        # Cerca negli attributi
        language = element.get('Language')
        if language:
            return language
        
        # Cerca nell'implementazione
        impl = element.find('.//Implementation')
        if impl is not None:
            for child in impl:
                if child.tag in ['ST', 'FBD', 'LD', 'IL', 'SFC']:
                    return child.tag
        
        return 'ST'  # Default: Structured Text
    
    def _extract_code(self, element: ET.Element) -> str:
        """Estrae il codice del POU."""
        # Cerca il codice nell'implementazione
        impl = element.find('.//Implementation')
        if impl is not None:
            # Cerca codice ST
            st_element = impl.find('.//ST')
            if st_element is not None and st_element.text:
                return st_element.text.strip()
            
            # Per altri linguaggi, restituisci rappresentazione XML
            code_parts = []
            for child in impl:
                if child.text and child.text.strip():
                    code_parts.append(child.text.strip())
            
            if code_parts:
                return '\n'.join(code_parts)
        
        return ""
    
    def _extract_pou_variables(self, element: ET.Element) -> List[VariableData]:
        """Estrae le variabili di un POU."""
        variables = []
        
        interface = element.find('.//Interface')
        if interface is not None:
            # Variabili di input
            variables.extend(self._parse_variable_section(
                interface.find('.//InputVars'), VariableType.INPUT
            ))
            
            # Variabili di output
            variables.extend(self._parse_variable_section(
                interface.find('.//OutputVars'), VariableType.OUTPUT
            ))
            
            # Variabili locali
            variables.extend(self._parse_variable_section(
                interface.find('.//LocalVars'), VariableType.LOCAL
            ))
        
        return variables
    
    def _parse_variable_section(self, section: Optional[ET.Element], 
                              var_type: VariableType) -> List[VariableData]:
        """Analizza una sezione di variabili."""
        variables = []
        
        if section is None:
            return variables
        
        for var_element in section.findall('.//Variable'):
            name = var_element.get('Name')
            if not name:
                continue
            
            # Estrai tipo dati
            type_element = var_element.find('.//Type')
            data_type = "BOOL"  # Default
            if type_element is not None:
                # Cerca tipo semplice
                for simple_type in ['BOOL', 'INT', 'REAL', 'STRING', 'DINT', 'WORD']:
                    if type_element.find(f'.//{simple_type}') is not None:
                        data_type = simple_type
                        break
            
            # Estrai valore iniziale
            initial_value = None
            init_element = var_element.find('.//InitialValue')
            if init_element is not None and init_element.text:
                initial_value = init_element.text.strip()
            
            # Estrai commento
            comment = self._extract_comment(var_element)
            
            # Estrai indirizzo
            address = var_element.get('Address')
            
            variables.append(VariableData(
                name=name,
                data_type=data_type,
                variable_type=var_type,
                initial_value=initial_value,
                comment=comment,
                address=address,
                attributes=var_element.attrib
            ))
        
        return variables
    
    def _extract_comment(self, element: ET.Element) -> Optional[str]:
        """Estrae il commento da un elemento."""
        comment_element = element.find('.//Comment')
        if comment_element is not None and comment_element.text:
            return comment_element.text.strip()
        return None
    
    def _find_external_pous(self, project_dir: Path) -> List[POUData]:
        """Cerca POU in file esterni."""
        pous = []
        
        # Cerca file .xml nella directory del progetto
        for xml_file in project_dir.glob('**/*.xml'):
            try:
                tree = ET.parse(xml_file)
                root = tree.getroot()
                
                # Cerca POU nel file
                pou_elements = root.findall('.//POU')
                for pou_element in pou_elements:
                    pou = self._parse_pou_element(pou_element)
                    if pou:
                        pous.append(pou)
            except (ET.ParseError, Exception):
                # Ignora file non validi
                continue
        
        return pous
    
    def _extract_configurations(self, root: ET.Element) -> List[ConfigurationData]:
        """Estrae le configurazioni del progetto."""
        configurations = []
        
        config_elements = root.findall('.//Configuration')
        for config_element in config_elements:
            name = config_element.get('Name', 'Default')
            
            config = ConfigurationData(
                name=name,
                attributes=config_element.attrib
            )
            
            # Estrai configurazioni I/O
            config.io_configurations = self._extract_io_configurations(config_element)
            
            # Estrai task
            config.tasks = self._extract_tasks(config_element)
            
            configurations.append(config)
        
        return configurations
    
    def _extract_io_configurations(self, config_element: ET.Element) -> List[IOConfigurationData]:
        """Estrae le configurazioni I/O."""
        io_configs = []
        
        device_elements = config_element.findall('.//Device')
        for device in device_elements:
            name = device.get('Name', 'Unknown')
            device_type = device.get('Type', 'Generic')
            address = device.get('Address', '')
            
            io_config = IOConfigurationData(
                name=name,
                device_type=device_type,
                address=address,
                comment=self._extract_comment(device)
            )
            
            # Estrai parametri
            param_elements = device.findall('.//Parameter')
            for param in param_elements:
                param_name = param.get('Name')
                param_value = param.get('Value') or param.text
                if param_name and param_value:
                    io_config.parameters[param_name] = param_value
            
            io_configs.append(io_config)
        
        return io_configs
    
    def _extract_tasks(self, config_element: ET.Element) -> List[TaskData]:
        """Estrae i task di sistema."""
        tasks = []
        
        task_elements = config_element.findall('.//Task')
        for task_element in task_elements:
            name = task_element.get('Name', 'Unknown')
            priority = int(task_element.get('Priority', '1'))
            interval = task_element.get('Interval')
            
            task = TaskData(
                name=name,
                priority=priority,
                interval=interval,
                comment=self._extract_comment(task_element)
            )
            
            # Estrai programmi associati
            program_elements = task_element.findall('.//ProgramCall')
            for prog in program_elements:
                prog_name = prog.get('Name')
                if prog_name:
                    task.programs.append(prog_name)
            
            tasks.append(task)
        
        return tasks
    
    def _extract_global_variables(self, root: ET.Element) -> List[VariableData]:
        """Estrae le variabili globali."""
        variables = []
        
        # Cerca liste di variabili globali
        global_var_lists = root.findall('.//GlobalVars')
        for var_list in global_var_lists:
            variables.extend(self._parse_variable_section(var_list, VariableType.GLOBAL))
        
        return variables
    
    def _extract_libraries(self, root: ET.Element) -> List[str]:
        """Estrae le librerie utilizzate."""
        libraries = []
        
        lib_elements = root.findall('.//Library')
        for lib in lib_elements:
            lib_name = lib.get('Name') or lib.text
            if lib_name and lib_name.strip():
                libraries.append(lib_name.strip())
        
        return libraries 