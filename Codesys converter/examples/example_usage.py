#!/usr/bin/env python3
"""
Esempio di utilizzo del backend del convertitore Codesys come servizio.
"""

import sys
from pathlib import Path

# Aggiungi il percorso del progetto
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.converter_service import CodesysConverterService, ConversionOptions
from backend.models import POUType


def esempio_conversione_base():
    """Esempio di conversione base di un progetto."""
    print("=== ESEMPIO: Conversione Base ===")
    
    # Crea il servizio
    service = CodesysConverterService()
    
    # File di progetto di esempio (sostituisci con un file reale)
    project_file = "path/to/your/project.codesys"
    
    # Controlla se il file esiste (per l'esempio, simula)
    if not Path(project_file).exists():
        print(f"File di esempio non trovato: {project_file}")
        print("Sostituisci 'project_file' con un file di progetto Codesys reale.")
        return
    
    try:
        # Conversione con opzioni di default
        result = service.convert_project(project_file)
        
        if result.success:
            print("✓ Conversione completata!")
            print(f"  Tempo: {result.conversion_time:.2f} secondi")
            print(f"  File generati:")
            for file_path in result.output_files:
                print(f"    - {file_path}")
        else:
            print("✗ Conversione fallita:")
            for error in result.errors:
                print(f"    {error}")
    
    except Exception as e:
        print(f"Errore: {e}")


def esempio_conversione_personalizzata():
    """Esempio di conversione con opzioni personalizzate."""
    print("\n=== ESEMPIO: Conversione Personalizzata ===")
    
    service = CodesysConverterService()
    project_file = "path/to/your/project.codesys"
    
    if not Path(project_file).exists():
        print(f"File di esempio non trovato: {project_file}")
        return
    
    # Crea opzioni personalizzate
    options = ConversionOptions()
    
    # Esporta solo POU e configurazioni
    options.export_pous = True
    options.export_configurations = True
    options.export_global_variables = False
    options.export_libraries = False
    options.export_metadata = True
    
    # Filtra solo programmi e function block
    options.pou_types_filter = [POUType.PROGRAM, POUType.FUNCTION_BLOCK]
    
    # Crea file separati
    options.separate_files = True
    
    # Output personalizzato
    options.output_directory = "./output_personalizzato/"
    options.output_filename = "mio_progetto"
    
    try:
        result = service.convert_project(project_file, options)
        
        if result.success:
            print("✓ Conversione personalizzata completata!")
            print(f"  Directory: {options.output_directory}")
            print(f"  File generati: {len(result.output_files)}")
        else:
            print("✗ Conversione fallita")
    
    except Exception as e:
        print(f"Errore: {e}")


def esempio_informazioni_progetto():
    """Esempio di come ottenere informazioni su un progetto."""
    print("\n=== ESEMPIO: Informazioni Progetto ===")
    
    service = CodesysConverterService()
    project_file = "path/to/your/project.codesys"
    
    if not Path(project_file).exists():
        print(f"File di esempio non trovato: {project_file}")
        return
    
    try:
        # Ottieni informazioni senza convertire
        info = service.get_project_info(project_file)
        
        print(f"Nome: {info.get('name', 'Unknown')}")
        print(f"Versione: {info.get('version', 'Unknown')}")
        print(f"Target: {info.get('target_system', 'Unknown')}")
        print(f"POU totali: {info.get('total_pous', 0)}")
        print(f"Configurazioni: {info.get('total_configurations', 0)}")
        
        # Mostra breakdown dei POU
        pou_breakdown = info.get('pou_breakdown', {})
        if pou_breakdown:
            print("Breakdown POU:")
            for pou_type, count in pou_breakdown.items():
                print(f"  {pou_type}: {count}")
        
        # Mostra nomi dei POU
        pou_names = info.get('pou_names', [])
        if pou_names:
            print(f"Primi 5 POU: {', '.join(pou_names[:5])}")
    
    except Exception as e:
        print(f"Errore: {e}")


def esempio_gestione_configurazioni():
    """Esempio di salvataggio e caricamento configurazioni."""
    print("\n=== ESEMPIO: Gestione Configurazioni ===")
    
    service = CodesysConverterService()
    
    # Crea una configurazione personalizzata
    options = ConversionOptions()
    options.export_pous = True
    options.export_configurations = False
    options.separate_files = True
    options.pou_types_filter = [POUType.PROGRAM]
    options.output_directory = "./configurazione_salvata/"
    
    # Salva la configurazione
    config_file = "my_config.json"
    try:
        service.save_conversion_options(options, config_file)
        print(f"✓ Configurazione salvata in: {config_file}")
        
        # Carica la configurazione
        loaded_options = service.load_conversion_options(config_file)
        if loaded_options:
            print("✓ Configurazione caricata correttamente")
            print(f"  Export POU: {loaded_options.export_pous}")
            print(f"  Export Config: {loaded_options.export_configurations}")
            print(f"  File separati: {loaded_options.separate_files}")
            print(f"  Directory output: {loaded_options.output_directory}")
        else:
            print("✗ Errore nel caricamento della configurazione")
    
    except Exception as e:
        print(f"Errore: {e}")


def esempio_integrazione_applicazione():
    """Esempio di come integrare il servizio in un'applicazione."""
    print("\n=== ESEMPIO: Integrazione in Applicazione ===")
    
    class MiaApplicazione:
        def __init__(self):
            self.converter = CodesysConverterService()
        
        def elabora_progetto(self, project_file: str) -> bool:
            """Elabora un progetto Codesys e restituisce True se successo."""
            try:
                # Prima ottieni informazioni
                info = self.converter.get_project_info(project_file)
                
                if 'error' in info:
                    print(f"Progetto non valido: {info['error']}")
                    return False
                
                print(f"Elaborazione progetto: {info.get('name', 'Unknown')}")
                
                # Configura opzioni in base al progetto
                options = ConversionOptions()
                
                # Se ci sono molti POU, usa file separati
                if info.get('total_pous', 0) > 10:
                    options.separate_files = True
                    print("  Molti POU trovati -> utilizzo file separati")
                
                # Se non ci sono configurazioni, non esportarle
                if info.get('total_configurations', 0) == 0:
                    options.export_configurations = False
                    print("  Nessuna configurazione -> salto esportazione configurazioni")
                
                # Esegui conversione
                result = self.converter.convert_project(project_file, options)
                
                if result.success:
                    print(f"  ✓ Progetto elaborato in {result.conversion_time:.2f}s")
                    return True
                else:
                    print(f"  ✗ Errore nell'elaborazione: {'; '.join(result.errors)}")
                    return False
            
            except Exception as e:
                print(f"  ✗ Errore: {e}")
                return False
        
        def elabora_batch(self, project_files: list) -> dict:
            """Elabora una lista di progetti e restituisce i risultati."""
            risultati = {
                'successi': 0,
                'fallimenti': 0,
                'file_elaborati': []
            }
            
            for project_file in project_files:
                print(f"\nElaborazione: {project_file}")
                
                if self.elabora_progetto(project_file):
                    risultati['successi'] += 1
                else:
                    risultati['fallimenti'] += 1
                
                risultati['file_elaborati'].append(project_file)
            
            return risultati
    
    # Utilizzo della classe
    app = MiaApplicazione()
    
    # Simula elaborazione batch (sostituisci con file reali)
    progetti_da_elaborare = [
        "progetto1.codesys",
        "progetto2.codesys",
        "progetto3.codesys"
    ]
    
    print("Simulazione elaborazione batch:")
    for progetto in progetti_da_elaborare:
        print(f"  {progetto} -> [Sostituisci con file reale]")


if __name__ == "__main__":
    print("ESEMPI DI UTILIZZO DEL CONVERTITORE CODESYS\n")
    
    # Esegui tutti gli esempi
    esempio_informazioni_progetto()
    esempio_conversione_base()
    esempio_conversione_personalizzata()
    esempio_gestione_configurazioni()
    esempio_integrazione_applicazione()
    
    print("\n" + "="*60)
    print("Per utilizzare questi esempi con file reali:")
    print("1. Sostituisci 'path/to/your/project.codesys' con un file reale")
    print("2. Assicurati che il file esista e sia un progetto Codesys valido")
    print("3. Modifica le opzioni secondo le tue esigenze")
    print("="*60) 