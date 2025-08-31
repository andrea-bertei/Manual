"""
Servizio principale per la conversione di progetti Codesys.
Questo modulo fornisce un'API unificata per l'utilizzo senza interfaccia grafica.
"""

from pathlib import Path
from typing import Dict, Any, Optional, List
import json
from datetime import datetime

from .codesys_parser import CodesysParser
from .xml_exporter import XMLExporter
from .models import ProjectData, POUType, VariableType


class ConversionOptions:
    """Opzioni per la conversione del progetto."""
    
    def __init__(self):
        # Opzioni di parsing
        self.parse_pous = True
        self.parse_configurations = True
        self.parse_global_variables = True
        self.parse_libraries = True
        self.parse_metadata = True
        
        # Opzioni di esportazione
        self.export_pous = True
        self.export_configurations = True
        self.export_global_variables = True
        self.export_libraries = True
        self.export_metadata = True
        self.format_output = True
        
        # Filtri
        self.pou_types_filter: List[POUType] = []  # Vuoto = tutti i tipi
        self.pou_names_filter: List[str] = []      # Vuoto = tutti i nomi
        
        # Output
        self.output_directory = ""
        self.output_filename = ""
        self.separate_files = False  # Se True, crea file separati per POU, Config, etc.
    
    def to_dict(self) -> Dict[str, Any]:
        """Converte le opzioni in dizionario."""
        return {
            'parse_pous': self.parse_pous,
            'parse_configurations': self.parse_configurations,
            'parse_global_variables': self.parse_global_variables,
            'parse_libraries': self.parse_libraries,
            'parse_metadata': self.parse_metadata,
            'export_pous': self.export_pous,
            'export_configurations': self.export_configurations,
            'export_global_variables': self.export_global_variables,
            'export_libraries': self.export_libraries,
            'export_metadata': self.export_metadata,
            'format_output': self.format_output,
            'pou_types_filter': [t.value for t in self.pou_types_filter],
            'pou_names_filter': self.pou_names_filter,
            'output_directory': self.output_directory,
            'output_filename': self.output_filename,
            'separate_files': self.separate_files
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ConversionOptions':
        """Crea opzioni da dizionario."""
        options = cls()
        
        # Opzioni di parsing
        options.parse_pous = data.get('parse_pous', True)
        options.parse_configurations = data.get('parse_configurations', True)
        options.parse_global_variables = data.get('parse_global_variables', True)
        options.parse_libraries = data.get('parse_libraries', True)
        options.parse_metadata = data.get('parse_metadata', True)
        
        # Opzioni di esportazione
        options.export_pous = data.get('export_pous', True)
        options.export_configurations = data.get('export_configurations', True)
        options.export_global_variables = data.get('export_global_variables', True)
        options.export_libraries = data.get('export_libraries', True)
        options.export_metadata = data.get('export_metadata', True)
        options.format_output = data.get('format_output', True)
        
        # Filtri
        pou_types_str = data.get('pou_types_filter', [])
        options.pou_types_filter = [POUType(t) for t in pou_types_str if t in [e.value for e in POUType]]
        options.pou_names_filter = data.get('pou_names_filter', [])
        
        # Output
        options.output_directory = data.get('output_directory', '')
        options.output_filename = data.get('output_filename', '')
        options.separate_files = data.get('separate_files', False)
        
        return options


class ConversionResult:
    """Risultato di una conversione."""
    
    def __init__(self):
        self.success = False
        self.project_data: Optional[ProjectData] = None
        self.output_files: List[str] = []
        self.errors: List[str] = []
        self.warnings: List[str] = []
        self.conversion_time: Optional[float] = None
        self.summary: Dict[str, Any] = {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Converte il risultato in dizionario."""
        return {
            'success': self.success,
            'output_files': self.output_files,
            'errors': self.errors,
            'warnings': self.warnings,
            'conversion_time': self.conversion_time,
            'summary': self.summary
        }


class CodesysConverterService:
    """Servizio principale per la conversione di progetti Codesys."""
    
    def __init__(self):
        self.parser = CodesysParser()
        self.exporter = XMLExporter()
        self.last_result: Optional[ConversionResult] = None
    
    def convert_project(self, project_path: str, 
                       options: Optional[ConversionOptions] = None) -> ConversionResult:
        """
        Converte un progetto Codesys in XML.
        
        Args:
            project_path: Percorso al file di progetto Codesys
            options: Opzioni di conversione
            
        Returns:
            ConversionResult: Risultato della conversione
        """
        start_time = datetime.now()
        result = ConversionResult()
        
        try:
            # Usa opzioni di default se non specificate
            if options is None:
                options = ConversionOptions()
            
            # Valida il percorso del progetto
            project_path = Path(project_path)
            if not project_path.exists():
                result.errors.append(f"File di progetto non trovato: {project_path}")
                return result
            
            # Parsing del progetto
            print(f"Parsing del progetto: {project_path}")
            project_data = self.parser.parse_project(str(project_path))
            
            # Applica filtri
            if options.pou_types_filter or options.pou_names_filter:
                project_data = self._apply_filters(project_data, options)
            
            # Determina i file di output
            output_files = self._determine_output_files(project_data, options, project_path)
            
            # Esportazione
            export_success = self._export_project_data(project_data, output_files, options)
            
            if export_success:
                result.success = True
                result.project_data = project_data
                result.output_files = list(output_files.values())
                result.summary = self.exporter.create_export_summary(project_data)
                
                print(f"Conversione completata con successo:")
                print(f"- File di output: {len(result.output_files)}")
                print(f"- POU trovati: {len(project_data.pous)}")
                print(f"- Configurazioni: {len(project_data.configurations)}")
            else:
                result.errors.append("Errore durante l'esportazione XML")
        
        except Exception as e:
            result.errors.append(f"Errore durante la conversione: {str(e)}")
            print(f"Errore: {e}")
        
        finally:
            # Calcola tempo di conversione
            end_time = datetime.now()
            result.conversion_time = (end_time - start_time).total_seconds()
            self.last_result = result
        
        return result
    
    def _apply_filters(self, project_data: ProjectData, options: ConversionOptions) -> ProjectData:
        """Applica i filtri ai dati del progetto."""
        filtered_data = ProjectData(
            name=project_data.name,
            version=project_data.version,
            target_system=project_data.target_system,
            metadata=project_data.metadata,
            libraries=project_data.libraries,
            global_variables=project_data.global_variables,
            configurations=project_data.configurations
        )
        
        # Filtra POU
        filtered_pous = []
        for pou in project_data.pous:
            # Filtro per tipo
            if options.pou_types_filter and pou.pou_type not in options.pou_types_filter:
                continue
            
            # Filtro per nome
            if options.pou_names_filter and pou.name not in options.pou_names_filter:
                continue
            
            filtered_pous.append(pou)
        
        filtered_data.pous = filtered_pous
        return filtered_data
    
    def _determine_output_files(self, project_data: ProjectData, 
                               options: ConversionOptions, 
                               project_path: Path) -> Dict[str, str]:
        """Determina i file di output in base alle opzioni."""
        output_files = {}
        
        # Directory di output
        if options.output_directory:
            output_dir = Path(options.output_directory)
        else:
            output_dir = project_path.parent / "xml_export"
        
        output_dir.mkdir(exist_ok=True)
        
        # Nome base del file
        if options.output_filename:
            base_name = options.output_filename
        else:
            base_name = project_data.name or project_path.stem
        
        if options.separate_files:
            # File separati per ogni tipo di elemento
            if options.export_pous and project_data.pous:
                output_files['pous'] = str(output_dir / f"{base_name}_pous.xml")
            
            if options.export_configurations and project_data.configurations:
                output_files['configurations'] = str(output_dir / f"{base_name}_configurations.xml")
            
            if options.export_global_variables and project_data.global_variables:
                output_files['global_vars'] = str(output_dir / f"{base_name}_global_variables.xml")
            
            if options.export_libraries and project_data.libraries:
                output_files['libraries'] = str(output_dir / f"{base_name}_libraries.xml")
        else:
            # File unico
            output_files['complete'] = str(output_dir / f"{base_name}.xml")
        
        return output_files
    
    def _export_project_data(self, project_data: ProjectData, 
                            output_files: Dict[str, str], 
                            options: ConversionOptions) -> bool:
        """Esporta i dati del progetto nei file specificati."""
        try:
            if 'complete' in output_files:
                # Esportazione completa in un singolo file
                export_options = {
                    'include_pous': options.export_pous,
                    'include_configurations': options.export_configurations,
                    'include_global_variables': options.export_global_variables,
                    'include_libraries': options.export_libraries,
                    'include_metadata': options.export_metadata,
                    'format_output': options.format_output
                }
                
                success = self.exporter.export_project(
                    project_data, output_files['complete'], export_options
                )
                
                if not success:
                    return False
            
            else:
                # Esportazioni separate
                if 'pous' in output_files:
                    success = self.exporter.export_pous_only(
                        project_data, output_files['pous']
                    )
                    if not success:
                        return False
                
                if 'configurations' in output_files:
                    success = self.exporter.export_configurations_only(
                        project_data, output_files['configurations']
                    )
                    if not success:
                        return False
                
                # Per variabili globali e librerie, creiamo esportazioni personalizzate
                if 'global_vars' in output_files:
                    export_options = {
                        'include_pous': False,
                        'include_configurations': False,
                        'include_global_variables': True,
                        'include_libraries': False,
                        'include_metadata': True,
                        'format_output': options.format_output
                    }
                    success = self.exporter.export_project(
                        project_data, output_files['global_vars'], export_options
                    )
                    if not success:
                        return False
                
                if 'libraries' in output_files:
                    export_options = {
                        'include_pous': False,
                        'include_configurations': False,
                        'include_global_variables': False,
                        'include_libraries': True,
                        'include_metadata': True,
                        'format_output': options.format_output
                    }
                    success = self.exporter.export_project(
                        project_data, output_files['libraries'], export_options
                    )
                    if not success:
                        return False
            
            return True
        
        except Exception as e:
            print(f"Errore durante l'esportazione: {e}")
            return False
    
    def get_project_info(self, project_path: str) -> Dict[str, Any]:
        """
        Ottiene informazioni di base su un progetto senza esportarlo.
        
        Args:
            project_path: Percorso al file di progetto
            
        Returns:
            Dict: Informazioni sul progetto
        """
        try:
            project_data = self.parser.parse_project(project_path)
            
            info = {
                'name': project_data.name,
                'version': project_data.version,
                'target_system': project_data.target_system,
                'total_pous': len(project_data.pous),
                'total_configurations': len(project_data.configurations),
                'total_global_variables': len(project_data.global_variables),
                'total_libraries': len(project_data.libraries),
                'pou_breakdown': {},
                'pou_names': [pou.name for pou in project_data.pous],
                'configuration_names': [config.name for config in project_data.configurations]
            }
            
            # Breakdown dei POU per tipo
            for pou_type in POUType:
                count = len([pou for pou in project_data.pous if pou.pou_type == pou_type])
                if count > 0:
                    info['pou_breakdown'][pou_type.value] = count
            
            return info
        
        except ValueError as e:
            # Errori di formato/parsing con messaggio utile
            return {
                'error': str(e),
                'name': 'Unknown',
                'version': 'Unknown',
                'target_system': 'Unknown',
                'is_binary_file': True
            }
        except Exception as e:
            return {
                'error': f"Errore nel parsing del progetto: {str(e)}",
                'name': 'Unknown',
                'version': 'Unknown',
                'target_system': 'Unknown'
            }
    
    def save_conversion_options(self, options: ConversionOptions, config_file: str):
        """Salva le opzioni di conversione in un file JSON."""
        try:
            config_data = {
                'conversion_options': options.to_dict(),
                'saved_at': datetime.now().isoformat()
            }
            
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(config_data, f, indent=2, ensure_ascii=False)
            
            print(f"Opzioni salvate in: {config_file}")
        
        except Exception as e:
            print(f"Errore nel salvataggio delle opzioni: {e}")
    
    def load_conversion_options(self, config_file: str) -> Optional[ConversionOptions]:
        """Carica le opzioni di conversione da un file JSON."""
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config_data = json.load(f)
            
            if 'conversion_options' in config_data:
                return ConversionOptions.from_dict(config_data['conversion_options'])
            
            return None
        
        except Exception as e:
            print(f"Errore nel caricamento delle opzioni: {e}")
            return None
    
    def get_last_result(self) -> Optional[ConversionResult]:
        """Restituisce il risultato dell'ultima conversione."""
        return self.last_result 