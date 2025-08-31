#!/usr/bin/env python3
"""
Entry point principale per il Convertitore Codesys XML.

Questo script può essere utilizzato sia con interfaccia grafica che come servizio da linea di comando.
"""

import sys
import argparse
from pathlib import Path
import json

# Aggiungi il percorso del modulo al PYTHONPATH
sys.path.insert(0, str(Path(__file__).parent))

from backend.converter_service import CodesysConverterService, ConversionOptions
from backend.models import POUType


def create_argument_parser():
    """Crea il parser per gli argomenti da linea di comando."""
    parser = argparse.ArgumentParser(
        description='Convertitore di progetti Codesys in formato XML',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Esempi di utilizzo:

  # Avvia con interfaccia grafica
  python main.py --gui

  # Conversione da linea di comando
  python main.py project.codesys -o output/

  # Conversione con opzioni specifiche
  python main.py project.codesys -o output/ --no-configurations --separate-files

  # Conversione con filtri
  python main.py project.codesys -o output/ --pou-types Program Function --pou-names MainProgram

  # Mostra solo informazioni sul progetto
  python main.py project.codesys --info-only
        """)
    
    # Modalità di esecuzione
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        '--gui', '-g',
        action='store_true',
        help='Avvia con interfaccia grafica'
    )
    
    mode_group.add_argument(
        'project_file',
        nargs='?',
        help='File di progetto Codesys da convertire (.project, .pro, .xml)'
    )
    
    # Opzioni di output
    parser.add_argument(
        '--output', '-o',
        help='Directory di output (default: ./xml_export/)'
    )
    
    parser.add_argument(
        '--filename',
        help='Nome del file di output (senza estensione)'
    )
    
    parser.add_argument(
        '--separate-files',
        action='store_true',
        help='Crea file separati per POU, configurazioni, etc.'
    )
    
    # Opzioni di esportazione
    export_group = parser.add_argument_group('Opzioni di esportazione')
    export_group.add_argument(
        '--no-pous',
        action='store_true',
        help='Non esportare i POU'
    )
    
    export_group.add_argument(
        '--no-configurations',
        action='store_true',
        help='Non esportare le configurazioni'
    )
    
    export_group.add_argument(
        '--no-global-variables',
        action='store_true',
        help='Non esportare le variabili globali'
    )
    
    export_group.add_argument(
        '--no-libraries',
        action='store_true',
        help='Non esportare le librerie'
    )
    
    export_group.add_argument(
        '--no-metadata',
        action='store_true',
        help='Non esportare i metadati'
    )
    
    # Filtri
    filter_group = parser.add_argument_group('Filtri')
    filter_group.add_argument(
        '--pou-types',
        nargs='+',
        choices=['Program', 'Function', 'FunctionBlock', 'Method', 'Property', 'Action'],
        help='Tipi di POU da esportare'
    )
    
    filter_group.add_argument(
        '--pou-names',
        nargs='+',
        help='Nomi specifici di POU da esportare'
    )
    
    # Opzioni di formattazione
    format_group = parser.add_argument_group('Formattazione')
    format_group.add_argument(
        '--no-format',
        action='store_true',
        help='Non formattare l\'output XML'
    )
    
    # Altre opzioni
    parser.add_argument(
        '--info-only',
        action='store_true',
        help='Mostra solo informazioni sul progetto senza convertire'
    )
    
    parser.add_argument(
        '--config',
        help='File di configurazione JSON da utilizzare'
    )
    
    parser.add_argument(
        '--save-config',
        help='Salva le opzioni in un file di configurazione'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Output dettagliato'
    )
    
    parser.add_argument(
        '--version',
        action='version',
        version='Codesys XML Converter v1.0'
    )
    
    return parser


def create_conversion_options_from_args(args) -> ConversionOptions:
    """Crea un oggetto ConversionOptions dagli argomenti da linea di comando."""
    options = ConversionOptions()
    
    # Opzioni di esportazione (inverte le flag --no-*)
    options.export_pous = not args.no_pous
    options.export_configurations = not args.no_configurations
    options.export_global_variables = not args.no_global_variables
    options.export_libraries = not args.no_libraries
    options.export_metadata = not args.no_metadata
    
    # Filtri
    if args.pou_types:
        options.pou_types_filter = [POUType(t) for t in args.pou_types]
    
    if args.pou_names:
        options.pou_names_filter = args.pou_names
    
    # Output
    if args.output:
        options.output_directory = args.output
    
    if args.filename:
        options.output_filename = args.filename
    
    options.separate_files = args.separate_files
    options.format_output = not args.no_format
    
    return options


def print_project_info(service: CodesysConverterService, project_file: str):
    """Stampa le informazioni del progetto."""
    print(f"Analisi del progetto: {project_file}")
    print("=" * 50)
    
    try:
        info = service.get_project_info(project_file)
        
        if 'error' in info:
            print(f"ERRORE: {info['error']}")
            return False
        
        print(f"Nome progetto: {info.get('name', 'Unknown')}")
        print(f"Versione: {info.get('version', 'Unknown')}")
        print(f"Sistema target: {info.get('target_system', 'Unknown')}")
        print()
        
        print("CONTENUTO:")
        print(f"  POU totali: {info.get('total_pous', 0)}")
        
        # Breakdown per tipo di POU
        pou_breakdown = info.get('pou_breakdown', {})
        if pou_breakdown:
            for pou_type, count in pou_breakdown.items():
                print(f"    - {pou_type}: {count}")
        
        print(f"  Configurazioni: {info.get('total_configurations', 0)}")
        print(f"  Variabili globali: {info.get('total_global_variables', 0)}")
        print(f"  Librerie: {info.get('total_libraries', 0)}")
        print()
        
        # Lista nomi POU
        pou_names = info.get('pou_names', [])
        if pou_names:
            print("POU TROVATI:")
            for name in pou_names[:20]:  # Mostra solo i primi 20
                print(f"  - {name}")
            if len(pou_names) > 20:
                print(f"  ... e altri {len(pou_names) - 20} POU")
            print()
        
        # Lista configurazioni
        config_names = info.get('configuration_names', [])
        if config_names:
            print("CONFIGURAZIONI:")
            for name in config_names:
                print(f"  - {name}")
        
        return True
        
    except Exception as e:
        print(f"ERRORE: {str(e)}")
        return False


def run_gui_mode():
    """Avvia l'applicazione in modalità GUI."""
    try:
        from frontend.gui_main import CodesysConverterGUI
        
        print("Avvio interfaccia grafica...")
        app = CodesysConverterGUI()
        app.run()
        
    except ImportError as e:
        print(f"ERRORE: Impossibile avviare l'interfaccia grafica: {e}")
        print("Assicurati che tkinter sia installato correttamente.")
        return False
    except Exception as e:
        print(f"ERRORE nell'interfaccia grafica: {e}")
        return False
    
    return True


def run_command_line_mode(args):
    """Esegue la conversione in modalità da linea di comando."""
    if not args.project_file:
        print("ERRORE: Specificare un file di progetto o utilizzare --gui")
        return False
    
    project_file = Path(args.project_file)
    if not project_file.exists():
        print(f"ERRORE: File di progetto non trovato: {project_file}")
        return False
    
    # Crea il servizio
    service = CodesysConverterService()
    
    # Se richiesto, mostra solo le informazioni
    if args.info_only:
        return print_project_info(service, str(project_file))
    
    # Carica configurazione se specificata
    if args.config:
        try:
            options = service.load_conversion_options(args.config)
            if not options:
                print(f"ERRORE: Impossibile caricare la configurazione da {args.config}")
                return False
            print(f"Configurazione caricata da: {args.config}")
        except Exception as e:
            print(f"ERRORE nel caricamento della configurazione: {e}")
            return False
    else:
        # Crea opzioni dagli argomenti
        options = create_conversion_options_from_args(args)
    
    # Imposta directory di output di default se non specificata
    if not options.output_directory:
        options.output_directory = str(project_file.parent / "xml_export")
    
    # Output dettagliato
    if args.verbose:
        print(f"File di progetto: {project_file}")
        print(f"Directory di output: {options.output_directory}")
        print(f"File separati: {'Sì' if options.separate_files else 'No'}")
        print(f"Formattazione: {'Sì' if options.format_output else 'No'}")
        print()
    
    # Esegui conversione
    print("Inizio conversione...")
    result = service.convert_project(str(project_file), options)
    
    if result.success:
        print("✓ Conversione completata con successo!")
        print(f"  Tempo: {result.conversion_time:.2f} secondi")
        print(f"  File generati: {len(result.output_files)}")
        
        if args.verbose:
            print("\n  File di output:")
            for output_file in result.output_files:
                print(f"    - {output_file}")
        
        # Mostra summary
        if result.summary and args.verbose:
            print(f"\n  RIEPILOGO:")
            print(f"    POU esportati: {result.summary.get('total_pous', 0)}")
            print(f"    Configurazioni: {result.summary.get('total_configurations', 0)}")
            print(f"    Variabili globali: {result.summary.get('total_global_variables', 0)}")
        
        # Salva configurazione se richiesto
        if args.save_config:
            try:
                service.save_conversion_options(options, args.save_config)
                print(f"  Configurazione salvata in: {args.save_config}")
            except Exception as e:
                print(f"  ATTENZIONE: Impossibile salvare la configurazione: {e}")
        
        return True
        
    else:
        print("✗ Conversione fallita!")
        for error in result.errors:
            print(f"  ERRORE: {error}")
        
        if result.warnings:
            print("  ATTENZIONI:")
            for warning in result.warnings:
                print(f"    - {warning}")
        
        return False


def main():
    """Funzione principale."""
    # Se siamo chiamati da utils, non fare nulla
    if len(sys.argv) > 0 and 'utils' in sys.argv[0]:
        return
    
    parser = create_argument_parser()
    args = parser.parse_args()
    
    # Determina la modalità di esecuzione
    if args.gui:
        # Modalità interfaccia grafica
        success = run_gui_mode()
    elif args.project_file or args.info_only:
        # Modalità linea di comando
        success = run_command_line_mode(args)
    else:
        # Nessun argomento specificato, mostra help
        parser.print_help()
        success = False
    
    # Exit code
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main() 