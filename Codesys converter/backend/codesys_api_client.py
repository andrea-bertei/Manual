"""
Client per interfacciarsi con le API di Codesys.
Permette di aprire e convertire progetti in formato proprietario usando Codesys Automation API.
"""

import os
import sys
import time
import tempfile
from pathlib import Path
from typing import Optional, Dict, Any, List
import subprocess
import json

try:
    import pythoncom
    import win32com.client
    CODESYS_API_AVAILABLE = True
except ImportError:
    CODESYS_API_AVAILABLE = False

from .models import ProjectData


class CodesysAPIClient:
    """Client per interfacciarsi con le API di Codesys."""
    
    def __init__(self):
        self.codesys_app = None
        self.current_project = None
        self.temp_dir = None
        
    def is_available(self) -> bool:
        """Controlla se le API di Codesys sono disponibili."""
        if not CODESYS_API_AVAILABLE:
            return False
        
        # Controlla se Codesys è installato
        return self._find_codesys_installation() is not None
    
    def _find_codesys_installation(self) -> Optional[str]:
        """Trova l'installazione di Codesys nel sistema."""
        possible_paths = [
            r"C:\Program Files\CODESYS\CODESYS\CODESYS.exe",
            r"C:\Program Files (x86)\CODESYS\CODESYS\CODESYS.exe",
            r"C:\Program Files\3S-Smart Software Solutions\CODESYS\CODESYS.exe",
            r"C:\Program Files (x86)\3S-Smart Software Solutions\CODESYS\CODESYS.exe",
        ]
        
        for path in possible_paths:
            if Path(path).exists():
                return path
        
        # Cerca nel registry
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, 
                              r"SOFTWARE\3S-Smart Software Solutions\CODESYS") as key:
                install_path = winreg.QueryValueEx(key, "InstallPath")[0]
                codesys_exe = Path(install_path) / "CODESYS.exe"
                if codesys_exe.exists():
                    return str(codesys_exe)
        except (ImportError, FileNotFoundError, OSError):
            pass
        
        return None
    
    def connect(self, headless: bool = True, timeout: int = 30) -> bool:
        """
        Connette alle API di Codesys.
        
        Args:
            headless: Se True, avvia Codesys senza interfaccia grafica
            timeout: Timeout in secondi per la connessione
            
        Returns:
            bool: True se la connessione è riuscita
        """
        if not self.is_available():
            raise RuntimeError("API Codesys non disponibili. Installa pywin32 e verifica che Codesys sia installato.")
        
        try:
            # Inizializza COM
            pythoncom.CoInitialize()
            
            # Prova a connettersi a un'istanza esistente
            try:
                self.codesys_app = win32com.client.GetActiveObject("CoDeSys.Application")
                print("✅ Connesso a istanza Codesys esistente")
                return True
            except:
                pass
            
            # Se non c'è un'istanza, ne crea una nuova
            try:
                self.codesys_app = win32com.client.Dispatch("CoDeSys.Application")
                
                if not headless:
                    self.codesys_app.Visible = True
                
                # Aspetta che Codesys si avvii
                start_time = time.time()
                while time.time() - start_time < timeout:
                    try:
                        # Testa se l'applicazione risponde
                        _ = self.codesys_app.Version
                        print("✅ Codesys avviato e connesso")
                        return True
                    except:
                        time.sleep(1)
                
                raise TimeoutError("Timeout durante l'avvio di Codesys")
                
            except Exception as e:
                print(f"❌ Errore nell'avvio di Codesys: {e}")
                return False
                
        except Exception as e:
            print(f"❌ Errore nella connessione alle API: {e}")
            return False
    
    def open_project(self, project_path: str) -> bool:
        """
        Apre un progetto Codesys.
        
        Args:
            project_path: Percorso al file di progetto
            
        Returns:
            bool: True se il progetto è stato aperto correttamente
        """
        if not self.codesys_app:
            raise RuntimeError("Non connesso alle API di Codesys")
        
        try:
            project_path = str(Path(project_path).resolve())
            
            # Chiudi il progetto corrente se presente
            if self.current_project:
                self.close_project()
            
            # Apri il nuovo progetto
            self.current_project = self.codesys_app.OpenProject(project_path)
            
            if self.current_project:
                print(f"✅ Progetto aperto: {project_path}")
                return True
            else:
                print(f"❌ Impossibile aprire il progetto: {project_path}")
                return False
                
        except Exception as e:
            print(f"❌ Errore nell'apertura del progetto: {e}")
            return False
    
    def export_to_xml(self, output_path: str, export_options: Optional[Dict[str, Any]] = None) -> bool:
        """
        Esporta il progetto corrente in formato PLCOpenXML.
        
        Args:
            output_path: Percorso dove salvare il file XML
            export_options: Opzioni di esportazione
            
        Returns:
            bool: True se l'esportazione è riuscita
        """
        if not self.current_project:
            raise RuntimeError("Nessun progetto aperto")
        
        try:
            output_path = str(Path(output_path).resolve())
            
            # Opzioni di default per l'esportazione
            if export_options is None:
                export_options = {
                    'ExportPOUs': True,
                    'ExportDataTypes': True,
                    'ExportGlobalVars': True,
                    'ExportVisualization': False,
                    'ExportDocumentation': True
                }
            
            # Esporta in PLCOpenXML
            success = self.current_project.ExportPLCOpenXML(output_path, export_options)
            
            if success and Path(output_path).exists():
                print(f"✅ Progetto esportato in XML: {output_path}")
                return True
            else:
                print(f"❌ Esportazione fallita")
                return False
                
        except Exception as e:
            print(f"❌ Errore durante l'esportazione: {e}")
            return False
    
    def get_project_info(self) -> Dict[str, Any]:
        """
        Ottiene informazioni sul progetto corrente.
        
        Returns:
            Dict: Informazioni del progetto
        """
        if not self.current_project:
            return {}
        
        try:
            info = {
                'name': getattr(self.current_project, 'Name', 'Unknown'),
                'version': getattr(self.current_project, 'Version', 'Unknown'),
                'author': getattr(self.current_project, 'Author', 'Unknown'),
                'created': getattr(self.current_project, 'Created', 'Unknown'),
                'modified': getattr(self.current_project, 'Modified', 'Unknown'),
            }
            
            # Conta POU
            try:
                pous = self.current_project.POUs
                info['total_pous'] = len(pous) if pous else 0
            except:
                info['total_pous'] = 0
            
            # Conta variabili globali
            try:
                global_vars = self.current_project.GlobalVars
                info['total_global_variables'] = len(global_vars) if global_vars else 0
            except:
                info['total_global_variables'] = 0
            
            return info
            
        except Exception as e:
            print(f"❌ Errore nell'ottenere informazioni progetto: {e}")
            return {}
    
    def close_project(self):
        """Chiude il progetto corrente."""
        if self.current_project:
            try:
                self.current_project.Close()
                self.current_project = None
                print("✅ Progetto chiuso")
            except Exception as e:
                print(f"❌ Errore nella chiusura del progetto: {e}")
    
    def disconnect(self):
        """Disconnette dalle API di Codesys."""
        try:
            self.close_project()
            
            if self.codesys_app:
                # Non chiudiamo l'applicazione se era già aperta
                self.codesys_app = None
            
            # Cleanup COM
            pythoncom.CoUninitialize()
            
            # Cleanup directory temporanea
            if self.temp_dir and Path(self.temp_dir).exists():
                import shutil
                shutil.rmtree(self.temp_dir, ignore_errors=True)
            
            print("✅ Disconnesso dalle API Codesys")
            
        except Exception as e:
            print(f"❌ Errore nella disconnessione: {e}")
    
    def convert_project_to_xml(self, project_path: str, output_path: str, 
                             export_options: Optional[Dict[str, Any]] = None) -> bool:
        """
        Converte un progetto Codesys proprietario in XML in un'unica operazione.
        
        Args:
            project_path: Percorso al file .project
            output_path: Percorso dove salvare l'XML
            export_options: Opzioni di esportazione
            
        Returns:
            bool: True se la conversione è riuscita
        """
        try:
            # Connetti se non già connesso
            if not self.codesys_app:
                if not self.connect():
                    return False
            
            # Apri il progetto
            if not self.open_project(project_path):
                return False
            
            # Esporta in XML
            success = self.export_to_xml(output_path, export_options)
            
            return success
            
        except Exception as e:
            print(f"❌ Errore nella conversione: {e}")
            return False
        finally:
            # Chiudi il progetto ma mantieni la connessione per altre conversioni
            if self.current_project:
                self.close_project()


class CodesysAPIManager:
    """Manager per gestire multiple conversioni con le API Codesys."""
    
    def __init__(self):
        self.client = CodesysAPIClient()
        self.connected = False
    
    def __enter__(self):
        if self.client.is_available():
            self.connected = self.client.connect(headless=True)
            if not self.connected:
                print("⚠️ Impossibile connettersi alle API Codesys")
        else:
            print("⚠️ API Codesys non disponibili")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.connected:
            self.client.disconnect()
    
    def is_connected(self) -> bool:
        """Controlla se siamo connessi alle API."""
        return self.connected
    
    def convert_project(self, project_path: str, output_path: str, 
                       export_options: Optional[Dict[str, Any]] = None) -> bool:
        """Converte un progetto usando le API."""
        if not self.connected:
            print("❌ Non connesso alle API Codesys")
            return False
        
        return self.client.convert_project_to_xml(project_path, output_path, export_options)
    
    def get_project_info(self, project_path: str) -> Dict[str, Any]:
        """Ottiene informazioni su un progetto."""
        if not self.connected:
            return {}
        
        try:
            if self.client.open_project(project_path):
                info = self.client.get_project_info()
                self.client.close_project()
                return info
            else:
                return {}
        except Exception as e:
            print(f"❌ Errore nell'ottenere info progetto: {e}")
            return {} 