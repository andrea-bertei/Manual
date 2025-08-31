#!/usr/bin/env python3
"""
Utilità per gestire file di progetto Codesys in vari formati.
"""

import sys
from pathlib import Path
import zipfile
import tempfile
import shutil

# Aggiungi il percorso del progetto
sys.path.insert(0, str(Path(__file__).parent.parent))


def analyze_codesys_file(file_path: str):
    """Analizza un file Codesys e fornisce informazioni sul formato."""
    file_path = Path(file_path)
    
    if not file_path.exists():
        print(f"❌ File non trovato: {file_path}")
        return
    
    print(f"📁 Analisi file: {file_path.name}")
    print(f"📏 Dimensione: {file_path.stat().st_size:,} bytes")
    print(f"📝 Estensione: {file_path.suffix}")
    
    try:
        # Leggi i primi bytes
        with open(file_path, 'rb') as f:
            header = f.read(100)
        
        print(f"🔍 Primi 20 bytes: {header[:20]}")
        
        # Controlla vari formati
        if header.startswith(b'PK'):
            print("✅ Formato: ZIP/Archive (potrebbe contenere XML)")
            analyze_zip_project(file_path)
            
        elif header.startswith(b'<?xml') or b'<Project' in header:
            print("✅ Formato: XML (supportato direttamente)")
            
        elif header.startswith(b'\x00') or len([b for b in header if b < 32 and b not in [9, 10, 13]]) > 10:
            print("❌ Formato: Binario (richiede esportazione da Codesys)")
            print_binary_help()
            
        else:
            try:
                header_str = header.decode('utf-8', errors='ignore')
                if '<' in header_str:
                    print("✅ Formato: Possibile XML con encoding diverso")
                else:
                    print("❓ Formato: Sconosciuto")
            except:
                print("❌ Formato: Non riconosciuto")
    
    except Exception as e:
        print(f"❌ Errore nell'analisi: {e}")


def analyze_zip_project(zip_path: Path):
    """Analizza un progetto Codesys in formato ZIP."""
    try:
        with zipfile.ZipFile(zip_path, 'r') as zip_file:
            files = zip_file.namelist()
            print(f"📦 File nell'archivio ({len(files)}):")
            
            xml_files = []
            for file_name in files[:10]:  # Mostra solo i primi 10
                print(f"   📄 {file_name}")
                if file_name.lower().endswith('.xml'):
                    xml_files.append(file_name)
            
            if len(files) > 10:
                print(f"   ... e altri {len(files) - 10} file")
            
            if xml_files:
                print(f"✅ Trovati {len(xml_files)} file XML che potrebbero essere estratti")
                return True
            else:
                print("❌ Nessun file XML trovato nell'archivio")
                return False
                
    except zipfile.BadZipFile:
        print("❌ Il file non è un archivio ZIP valido")
        return False
    except Exception as e:
        print(f"❌ Errore nell'analisi dell'archivio: {e}")
        return False


def extract_xml_from_zip(zip_path: str, output_dir: str = None):
    """Estrae file XML da un archivio Codesys."""
    zip_path = Path(zip_path)
    
    if output_dir is None:
        output_dir = zip_path.parent / f"{zip_path.stem}_extracted"
    else:
        output_dir = Path(output_dir)
    
    output_dir.mkdir(exist_ok=True)
    
    try:
        with zipfile.ZipFile(zip_path, 'r') as zip_file:
            xml_files = [f for f in zip_file.namelist() if f.lower().endswith('.xml')]
            
            if not xml_files:
                print("❌ Nessun file XML trovato nell'archivio")
                return []
            
            extracted_files = []
            for xml_file in xml_files:
                # Estrai il file
                zip_file.extract(xml_file, output_dir)
                extracted_path = output_dir / xml_file
                extracted_files.append(str(extracted_path))
                print(f"✅ Estratto: {extracted_path}")
            
            print(f"🎉 Estratti {len(extracted_files)} file XML in: {output_dir}")
            return extracted_files
            
    except Exception as e:
        print(f"❌ Errore nell'estrazione: {e}")
        return []


def print_binary_help():
    """Stampa le istruzioni per convertire file binari."""
    print("\n" + "="*60)
    print("🔧 COME CONVERTIRE FILE BINARI CODESYS")
    print("="*60)
    print("Il file è in formato binario proprietario di Codesys.")
    print("Per convertirlo, devi prima esportarlo da Codesys IDE:")
    print()
    print("OPZIONE 1 - Export PLCOpenXML:")
    print("1. Apri il progetto in Codesys")
    print("2. File > Export > PLCOpenXML...")
    print("3. Salva come file .xml")
    print("4. Usa il file .xml con questo convertitore")
    print()
    print("OPZIONE 2 - Project Archive:")
    print("1. Apri il progetto in Codesys")
    print("2. File > Export > Project Archive...")
    print("3. Salva come file .project o .projectarchive")
    print("4. Il nostro convertitore potrà estrarre gli XML")
    print()
    print("OPZIONE 3 - File di installazione:")
    print("1. File > Export > Project Archive for Installation...")
    print("2. Questo crea un archivio con XML leggibili")
    print("="*60)


def main():
    """Funzione principale dello script di utilità."""
    if len(sys.argv) != 2:
        print("Uso: python utils/codesys_helper.py <file_codesys>")
        print()
        print("Questo script analizza file di progetto Codesys e fornisce")
        print("informazioni sul formato e suggerimenti per la conversione.")
        return
    
    file_path = sys.argv[1]
    analyze_codesys_file(file_path)
    
    # Se è un ZIP, offri di estrarre
    if Path(file_path).suffix.lower() in ['.zip', '.projectarchive']:
        response = input("\n❓ Vuoi tentare di estrarre file XML dall'archivio? (s/n): ")
        if response.lower().startswith('s'):
            extracted = extract_xml_from_zip(file_path)
            if extracted:
                print(f"\n✅ File estratti. Ora puoi usare il convertitore con:")
                for xml_file in extracted:
                    print(f"   python main.py \"{xml_file}\" -o output/")


if __name__ == "__main__":
    main() 