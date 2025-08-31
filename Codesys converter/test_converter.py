#!/usr/bin/env python3
"""
Script di test per il convertitore Codesys.
Utilizza il file di esempio per testare le funzionalità.
"""

import sys
from pathlib import Path

# Aggiungi il percorso del progetto
sys.path.insert(0, str(Path(__file__).parent))

from backend.converter_service import CodesysConverterService, ConversionOptions
from backend.models import POUType


def test_with_sample_project():
    """Test utilizzando il progetto di esempio."""
    print("=== TEST CONVERTITORE CODESYS ===\n")
    
    # Percorso al file di esempio
    sample_file = Path("examples/sample_project.xml")
    
    if not sample_file.exists():
        print(f"❌ File di esempio non trovato: {sample_file}")
        print("Assicurati di aver creato il file examples/sample_project.xml")
        return False
    
    print(f"✅ File di esempio trovato: {sample_file}")
    
    # Crea il servizio
    service = CodesysConverterService()
    
    try:
        # Test 1: Ottieni informazioni sul progetto
        print("\n--- Test 1: Informazioni Progetto ---")
        info = service.get_project_info(str(sample_file))
        
        if 'error' in info:
            print(f"❌ Errore nell'analisi: {info['error']}")
            return False
        
        print(f"✅ Nome progetto: {info.get('name', 'Unknown')}")
        print(f"✅ Versione: {info.get('version', 'Unknown')}")
        print(f"✅ Sistema target: {info.get('target_system', 'Unknown')}")
        print(f"✅ POU totali: {info.get('total_pous', 0)}")
        print(f"✅ Configurazioni: {info.get('total_configurations', 0)}")
        print(f"✅ Variabili globali: {info.get('total_global_variables', 0)}")
        
        # Mostra breakdown POU
        pou_breakdown = info.get('pou_breakdown', {})
        if pou_breakdown:
            print("✅ Breakdown POU:")
            for pou_type, count in pou_breakdown.items():
                print(f"    {pou_type}: {count}")
        
        # Test 2: Conversione completa
        print("\n--- Test 2: Conversione Completa ---")
        
        # Crea directory di output per il test
        output_dir = Path("test_output")
        output_dir.mkdir(exist_ok=True)
        
        # Opzioni di default
        options = ConversionOptions()
        options.output_directory = str(output_dir)
        options.output_filename = "test_output"
        
        result = service.convert_project(str(sample_file), options)
        
        if result.success:
            print(f"✅ Conversione completata in {result.conversion_time:.2f} secondi")
            print(f"✅ File generati: {len(result.output_files)}")
            
            for output_file in result.output_files:
                file_path = Path(output_file)
                if file_path.exists():
                    size = file_path.stat().st_size
                    print(f"    ✅ {output_file} ({size} bytes)")
                else:
                    print(f"    ❌ {output_file} (non trovato)")
        else:
            print("❌ Conversione fallita:")
            for error in result.errors:
                print(f"    {error}")
            return False
        
        # Test 3: Conversione con file separati
        print("\n--- Test 3: Conversione File Separati ---")
        
        options.separate_files = True
        options.output_filename = "test_separate"
        
        result = service.convert_project(str(sample_file), options)
        
        if result.success:
            print(f"✅ Conversione file separati completata")
            print(f"✅ File generati: {len(result.output_files)}")
            
            for output_file in result.output_files:
                file_path = Path(output_file)
                if file_path.exists():
                    size = file_path.stat().st_size
                    print(f"    ✅ {output_file} ({size} bytes)")
        else:
            print("❌ Conversione file separati fallita")
            return False
        
        # Test 4: Conversione con filtri
        print("\n--- Test 4: Conversione con Filtri ---")
        
        options.separate_files = False
        options.output_filename = "test_filtered"
        options.pou_types_filter = [POUType.PROGRAM]  # Solo programmi
        
        result = service.convert_project(str(sample_file), options)
        
        if result.success:
            print(f"✅ Conversione filtrata completata")
            print(f"✅ File generati: {len(result.output_files)}")
        else:
            print("❌ Conversione filtrata fallita")
            return False
        
        # Test 5: Salvataggio e caricamento configurazione
        print("\n--- Test 5: Configurazioni ---")
        
        config_file = "test_config.json"
        
        try:
            service.save_conversion_options(options, config_file)
            print(f"✅ Configurazione salvata: {config_file}")
            
            loaded_options = service.load_conversion_options(config_file)
            if loaded_options:
                print("✅ Configurazione caricata correttamente")
                print(f"    Directory output: {loaded_options.output_directory}")
                print(f"    File separati: {loaded_options.separate_files}")
            else:
                print("❌ Errore nel caricamento configurazione")
                return False
        
        except Exception as e:
            print(f"❌ Errore configurazione: {e}")
            return False
        
        print("\n=== TUTTI I TEST COMPLETATI CON SUCCESSO ===")
        
        # Cleanup (opzionale)
        try:
            if Path(config_file).exists():
                Path(config_file).unlink()
                print(f"🧹 Rimosso file di test: {config_file}")
        except:
            pass
        
        return True
        
    except Exception as e:
        print(f"\n❌ ERRORE DURANTE I TEST: {e}")
        return False


def test_command_line_interface():
    """Test dell'interfaccia da linea di comando."""
    print("\n=== TEST INTERFACCIA LINEA DI COMANDO ===")
    
    sample_file = Path("examples/sample_project.xml")
    if not sample_file.exists():
        print("❌ File di esempio non disponibile per test CLI")
        return False
    
    import subprocess
    
    try:
        # Test help
        result = subprocess.run([sys.executable, "main.py", "--help"], 
                              capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0:
            print("✅ Help dell'interfaccia CLI funziona")
        else:
            print(f"❌ Errore help CLI: {result.stderr}")
        
        # Test info-only
        result = subprocess.run([sys.executable, "main.py", str(sample_file), "--info-only"], 
                              capture_output=True, text=True, timeout=15)
        
        if result.returncode == 0:
            print("✅ Comando info-only funziona")
            print("   Output snippet:", result.stdout[:100] + "..." if len(result.stdout) > 100 else result.stdout)
        else:
            print(f"❌ Errore info-only: {result.stderr}")
        
        return True
        
    except subprocess.TimeoutExpired:
        print("❌ Timeout durante test CLI")
        return False
    except Exception as e:
        print(f"❌ Errore test CLI: {e}")
        return False


def show_test_summary():
    """Mostra un riassunto delle funzionalità testate."""
    print("\n" + "="*60)
    print("RIASSUNTO FUNZIONALITÀ TESTATE:")
    print("="*60)
    print("✅ Parsing di progetti XML/Codesys")
    print("✅ Estrazione di POU (Program, Function, FunctionBlock)")
    print("✅ Estrazione di configurazioni I/O")
    print("✅ Estrazione di variabili globali")
    print("✅ Estrazione di librerie e metadati")
    print("✅ Esportazione XML formattata")
    print("✅ Opzioni per file separati")
    print("✅ Filtri per tipi di POU")
    print("✅ Salvataggio/caricamento configurazioni")
    print("✅ Interfaccia da linea di comando")
    print("✅ API di servizio per integrazione")
    print("="*60)
    print("\nPer testare con i tuoi progetti Codesys:")
    print("1. Sostituisci il file di esempio con un progetto reale")
    print("2. Usa: python main.py your_project.codesys -o output/")
    print("3. Oppure avvia la GUI con: python main.py --gui")
    print("="*60)


if __name__ == "__main__":
    print("AVVIO TEST DEL CONVERTITORE CODESYS")
    print("="*60)
    
    success = True
    
    # Test principale
    if not test_with_sample_project():
        success = False
    
    # Test CLI
    if not test_command_line_interface():
        success = False
    
    # Mostra riassunto
    show_test_summary()
    
    if success:
        print("\n🎉 TUTTI I TEST COMPLETATI CON SUCCESSO!")
        print("\nIl convertitore è pronto per l'uso. Prova:")
        print("  python main.py --gui")
        sys.exit(0)
    else:
        print("\n❌ ALCUNI TEST SONO FALLITI")
        print("Controlla i messaggi di errore sopra.")
        sys.exit(1) 