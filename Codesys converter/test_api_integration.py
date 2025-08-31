#!/usr/bin/env python3
"""
Test per l'integrazione con le API di Codesys.
Verifica se le API sono disponibili e possono convertire file proprietari.
"""

import sys
from pathlib import Path

# Aggiungi il percorso del progetto
sys.path.insert(0, str(Path(__file__).parent))

from backend.codesys_api_client import CodesysAPIClient, CodesysAPIManager


def test_api_availability():
    """Testa se le API di Codesys sono disponibili."""
    print("=== TEST DISPONIBILITÀ API CODESYS ===\n")
    
    client = CodesysAPIClient()
    
    # Test 1: Verifica pywin32
    try:
        import pythoncom
        import win32com.client
        print("✅ pywin32 installato correttamente")
    except ImportError as e:
        print(f"❌ pywin32 non installato: {e}")
        print("   Installa con: pip install pywin32")
        return False
    
    # Test 2: Verifica installazione Codesys
    codesys_path = client._find_codesys_installation()
    if codesys_path:
        print(f"✅ Codesys trovato: {codesys_path}")
    else:
        print("❌ Codesys non trovato nel sistema")
        print("   Installa Codesys Development System")
        return False
    
    # Test 3: Verifica disponibilità API
    if client.is_available():
        print("✅ API Codesys disponibili")
        return True
    else:
        print("❌ API Codesys non disponibili")
        return False


def test_api_connection():
    """Testa la connessione alle API."""
    print("\n=== TEST CONNESSIONE API ===\n")
    
    try:
        with CodesysAPIManager() as api_manager:
            if api_manager.is_connected():
                print("✅ Connessione alle API riuscita")
                return True
            else:
                print("❌ Impossibile connettersi alle API")
                return False
    except Exception as e:
        print(f"❌ Errore nella connessione: {e}")
        return False


def test_project_conversion():
    """Testa la conversione di un progetto."""
    print("\n=== TEST CONVERSIONE PROGETTO ===\n")
    
    # File di test
    test_project = r"D:\Download\Greenhouse Simulator.project"
    
    if not Path(test_project).exists():
        print(f"⚠️ File di test non trovato: {test_project}")
        print("   Modifica il percorso nel file test_api_integration.py")
        return False
    
    print(f"📁 File di test: {test_project}")
    
    try:
        with CodesysAPIManager() as api_manager:
            if not api_manager.is_connected():
                print("❌ Non connesso alle API")
                return False
            
            # Test info progetto
            print("🔍 Ottieni informazioni progetto...")
            info = api_manager.get_project_info(test_project)
            
            if info:
                print("✅ Informazioni progetto ottenute:")
                for key, value in info.items():
                    print(f"   {key}: {value}")
            else:
                print("❌ Impossibile ottenere informazioni progetto")
                return False
            
            # Test conversione
            output_xml = Path("test_api_output.xml")
            print(f"🔄 Conversione in XML: {output_xml}")
            
            success = api_manager.convert_project(test_project, str(output_xml))
            
            if success and output_xml.exists():
                size = output_xml.stat().st_size
                print(f"✅ Conversione riuscita! File XML: {size:,} bytes")
                
                # Cleanup
                output_xml.unlink()
                print("🧹 File temporaneo rimosso")
                
                return True
            else:
                print("❌ Conversione fallita")
                return False
                
    except Exception as e:
        print(f"❌ Errore durante il test: {e}")
        return False


def test_full_integration():
    """Testa l'integrazione completa con il convertitore."""
    print("\n=== TEST INTEGRAZIONE COMPLETA ===\n")
    
    from backend.converter_service import CodesysConverterService
    
    # File di test
    test_project = r"D:\Download\Greenhouse Simulator.project"
    
    if not Path(test_project).exists():
        print(f"⚠️ File di test non trovato: {test_project}")
        return False
    
    try:
        service = CodesysConverterService()
        
        print("🔍 Test get_project_info con API...")
        info = service.get_project_info(test_project)
        
        if 'error' in info:
            print(f"❌ Errore nell'analisi: {info['error']}")
            return False
        
        print("✅ Informazioni progetto ottenute tramite API:")
        for key, value in info.items():
            print(f"   {key}: {value}")
        
        print("\n🔄 Test conversione completa...")
        result = service.convert_project(test_project)
        
        if result.success:
            print(f"✅ Conversione completa riuscita!")
            print(f"   Tempo: {result.conversion_time:.2f} secondi")
            print(f"   File generati: {len(result.output_files)}")
            for file_path in result.output_files:
                print(f"     - {file_path}")
            return True
        else:
            print("❌ Conversione completa fallita:")
            for error in result.errors:
                print(f"     {error}")
            return False
            
    except Exception as e:
        print(f"❌ Errore nell'integrazione: {e}")
        return False


def main():
    """Funzione principale del test."""
    print("TEST INTEGRAZIONE API CODESYS")
    print("="*50)
    
    results = []
    
    # Test 1: Disponibilità
    results.append(("Disponibilità API", test_api_availability()))
    
    # Test 2: Connessione (solo se API disponibili)
    if results[0][1]:
        results.append(("Connessione API", test_api_connection()))
        
        # Test 3: Conversione (solo se connessione OK)
        if results[1][1]:
            results.append(("Conversione Progetto", test_project_conversion()))
            
            # Test 4: Integrazione completa
            if results[2][1]:
                results.append(("Integrazione Completa", test_full_integration()))
    
    # Risultati finali
    print("\n" + "="*50)
    print("RISULTATI TEST:")
    print("="*50)
    
    for test_name, success in results:
        status = "✅ PASSED" if success else "❌ FAILED"
        print(f"{test_name:.<30} {status}")
    
    total_passed = sum(1 for _, success in results if success)
    print(f"\nTest passati: {total_passed}/{len(results)}")
    
    if total_passed == len(results):
        print("\n🎉 TUTTI I TEST PASSATI!")
        print("Il convertitore può utilizzare le API Codesys per file proprietari!")
    else:
        print("\n⚠️ ALCUNI TEST FALLITI")
        print("Controlla i requisiti:")
        print("1. pip install pywin32")
        print("2. Codesys Development System installato")
        print("3. File di test disponibile")


if __name__ == "__main__":
    main() 