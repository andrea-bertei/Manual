"""
Componenti UI riutilizzabili per l'interfaccia grafica.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import Callable, Optional, Dict, Any, List
from pathlib import Path


class FileSelectFrame(ttk.Frame):
    """Frame per la selezione di file."""
    
    def __init__(self, parent, label_text: str, file_types: List[tuple], 
                 on_file_selected: Optional[Callable[[str], None]] = None):
        super().__init__(parent)
        
        self.file_types = file_types
        self.on_file_selected = on_file_selected
        self.selected_file = tk.StringVar()
        
        # Layout
        self.grid_columnconfigure(1, weight=1)
        
        # Label
        ttk.Label(self, text=label_text).grid(row=0, column=0, sticky='w', padx=(0, 10))
        
        # Entry per il percorso
        self.file_entry = ttk.Entry(self, textvariable=self.selected_file, state='readonly')
        self.file_entry.grid(row=0, column=1, sticky='ew', padx=(0, 10))
        
        # Bottone Browse
        ttk.Button(self, text="Sfoglia...", command=self._browse_file).grid(row=0, column=2)
    
    def _browse_file(self):
        """Apre il dialog per la selezione del file."""
        filename = filedialog.askopenfilename(
            title="Seleziona file di progetto Codesys",
            filetypes=self.file_types
        )
        
        if filename:
            self.selected_file.set(filename)
            if self.on_file_selected:
                self.on_file_selected(filename)
    
    def get_selected_file(self) -> str:
        """Restituisce il file selezionato."""
        return self.selected_file.get()
    
    def set_file(self, filepath: str):
        """Imposta il file selezionato."""
        self.selected_file.set(filepath)


class DirectorySelectFrame(ttk.Frame):
    """Frame per la selezione di directory."""
    
    def __init__(self, parent, label_text: str, 
                 on_directory_selected: Optional[Callable[[str], None]] = None):
        super().__init__(parent)
        
        self.on_directory_selected = on_directory_selected
        self.selected_directory = tk.StringVar()
        
        # Layout
        self.grid_columnconfigure(1, weight=1)
        
        # Label
        ttk.Label(self, text=label_text).grid(row=0, column=0, sticky='w', padx=(0, 10))
        
        # Entry per il percorso
        self.dir_entry = ttk.Entry(self, textvariable=self.selected_directory, state='readonly')
        self.dir_entry.grid(row=0, column=1, sticky='ew', padx=(0, 10))
        
        # Bottone Browse
        ttk.Button(self, text="Sfoglia...", command=self._browse_directory).grid(row=0, column=2)
    
    def _browse_directory(self):
        """Apre il dialog per la selezione della directory."""
        directory = filedialog.askdirectory(
            title="Seleziona directory di output"
        )
        
        if directory:
            self.selected_directory.set(directory)
            if self.on_directory_selected:
                self.on_directory_selected(directory)
    
    def get_selected_directory(self) -> str:
        """Restituisce la directory selezionata."""
        return self.selected_directory.get()
    
    def set_directory(self, dirpath: str):
        """Imposta la directory selezionata."""
        self.selected_directory.set(dirpath)


class CheckboxGroup(ttk.LabelFrame):
    """Gruppo di checkbox con label."""
    
    def __init__(self, parent, title: str, options: Dict[str, str], 
                 default_values: Optional[Dict[str, bool]] = None):
        super().__init__(parent, text=title)
        
        self.options = options
        self.checkboxes = {}
        self.variables = {}
        
        # Crea le checkbox
        row = 0
        for key, label in options.items():
            var = tk.BooleanVar()
            default_value = default_values.get(key, True) if default_values else True
            var.set(default_value)
            
            checkbox = ttk.Checkbutton(self, text=label, variable=var)
            checkbox.grid(row=row, column=0, sticky='w', padx=10, pady=2)
            
            self.variables[key] = var
            self.checkboxes[key] = checkbox
            row += 1
    
    def get_values(self) -> Dict[str, bool]:
        """Restituisce i valori selezionati."""
        return {key: var.get() for key, var in self.variables.items()}
    
    def set_values(self, values: Dict[str, bool]):
        """Imposta i valori delle checkbox."""
        for key, value in values.items():
            if key in self.variables:
                self.variables[key].set(value)
    
    def enable_all(self):
        """Abilita tutte le checkbox."""
        for checkbox in self.checkboxes.values():
            checkbox.configure(state='normal')
    
    def disable_all(self):
        """Disabilita tutte le checkbox."""
        for checkbox in self.checkboxes.values():
            checkbox.configure(state='disabled')


class ProgressDialog:
    """Dialog per mostrare il progresso di un'operazione."""
    
    def __init__(self, parent, title: str, message: str):
        self.parent = parent
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Centra il dialog
        self.dialog.geometry("400x150")
        self._center_dialog()
        
        # Layout
        frame = ttk.Frame(self.dialog)
        frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Messaggio
        ttk.Label(frame, text=message).pack(pady=(0, 20))
        
        # Progress bar
        self.progress = ttk.Progressbar(frame, mode='indeterminate')
        self.progress.pack(fill='x', pady=(0, 20))
        
        # Bottone cancel
        self.cancel_button = ttk.Button(frame, text="Annulla", command=self._cancel)
        self.cancel_button.pack()
        
        self.cancelled = False
        self.progress.start(10)
    
    def _center_dialog(self):
        """Centra il dialog rispetto al parent."""
        self.dialog.update_idletasks()
        x = (self.parent.winfo_x() + self.parent.winfo_width() // 2 - 
             self.dialog.winfo_width() // 2)
        y = (self.parent.winfo_y() + self.parent.winfo_height() // 2 - 
             self.dialog.winfo_height() // 2)
        self.dialog.geometry(f"+{x}+{y}")
    
    def _cancel(self):
        """Gestisce la cancellazione."""
        self.cancelled = True
        self.close()
    
    def close(self):
        """Chiude il dialog."""
        self.progress.stop()
        self.dialog.destroy()
    
    def is_cancelled(self) -> bool:
        """Restituisce True se l'operazione è stata cancellata."""
        return self.cancelled


class ProjectInfoFrame(ttk.LabelFrame):
    """Frame per mostrare informazioni sul progetto."""
    
    def __init__(self, parent):
        super().__init__(parent, text="Informazioni Progetto")
        
        # Variabili per le informazioni
        self.project_name = tk.StringVar(value="Nessun progetto caricato")
        self.project_version = tk.StringVar(value="-")
        self.target_system = tk.StringVar(value="-")
        self.total_pous = tk.StringVar(value="0")
        self.total_configurations = tk.StringVar(value="0")
        self.total_global_vars = tk.StringVar(value="0")
        
        self._create_info_display()
    
    def _create_info_display(self):
        """Crea il display delle informazioni."""
        # Layout a griglia
        info_data = [
            ("Nome:", self.project_name),
            ("Versione:", self.project_version),
            ("Sistema Target:", self.target_system),
            ("POU totali:", self.total_pous),
            ("Configurazioni:", self.total_configurations),
            ("Variabili globali:", self.total_global_vars)
        ]
        
        for row, (label_text, variable) in enumerate(info_data):
            ttk.Label(self, text=label_text).grid(row=row, column=0, sticky='w', padx=10, pady=2)
            ttk.Label(self, textvariable=variable, foreground='blue').grid(
                row=row, column=1, sticky='w', padx=(10, 20), pady=2
            )
    
    def update_info(self, project_info: Dict[str, Any]):
        """Aggiorna le informazioni del progetto."""
        self.project_name.set(project_info.get('name', 'Unknown'))
        self.project_version.set(project_info.get('version', 'Unknown'))
        self.target_system.set(project_info.get('target_system', 'Unknown'))
        self.total_pous.set(str(project_info.get('total_pous', 0)))
        self.total_configurations.set(str(project_info.get('total_configurations', 0)))
        self.total_global_vars.set(str(project_info.get('total_global_variables', 0)))
    
    def clear_info(self):
        """Pulisce le informazioni."""
        self.project_name.set("Nessun progetto caricato")
        self.project_version.set("-")
        self.target_system.set("-")
        self.total_pous.set("0")
        self.total_configurations.set("0")
        self.total_global_vars.set("0")


class FilterFrame(ttk.LabelFrame):
    """Frame per i filtri di esportazione."""
    
    def __init__(self, parent):
        super().__init__(parent, text="Filtri")
        
        # Filtro per tipi di POU
        ttk.Label(self, text="Tipi POU da esportare:").grid(row=0, column=0, sticky='w', padx=10, pady=5)
        
        self.pou_type_vars = {}
        pou_types = ['Program', 'Function', 'FunctionBlock', 'Method', 'Property', 'Action']
        
        for i, pou_type in enumerate(pou_types):
            var = tk.BooleanVar(value=True)
            cb = ttk.Checkbutton(self, text=pou_type, variable=var)
            cb.grid(row=1 + i // 3, column=i % 3, sticky='w', padx=10, pady=2)
            self.pou_type_vars[pou_type] = var
        
        # Filtro per nomi specifici
        ttk.Label(self, text="Nomi POU specifici (separati da virgola):").grid(
            row=4, column=0, columnspan=3, sticky='w', padx=10, pady=(15, 5)
        )
        
        self.pou_names_entry = ttk.Entry(self, width=50)
        self.pou_names_entry.grid(row=5, column=0, columnspan=3, sticky='ew', padx=10, pady=5)
        
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.grid_columnconfigure(2, weight=1)
    
    def get_pou_type_filters(self) -> List[str]:
        """Restituisce i tipi di POU selezionati."""
        return [pou_type for pou_type, var in self.pou_type_vars.items() if var.get()]
    
    def get_pou_name_filters(self) -> List[str]:
        """Restituisce i nomi di POU specificati."""
        names_text = self.pou_names_entry.get().strip()
        if not names_text:
            return []
        
        return [name.strip() for name in names_text.split(',') if name.strip()]
    
    def set_pou_type_filters(self, selected_types: List[str]):
        """Imposta i tipi di POU selezionati."""
        for pou_type, var in self.pou_type_vars.items():
            var.set(pou_type in selected_types)
    
    def set_pou_name_filters(self, names: List[str]):
        """Imposta i nomi di POU."""
        self.pou_names_entry.delete(0, tk.END)
        if names:
            self.pou_names_entry.insert(0, ', '.join(names))


class StatusBar(ttk.Frame):
    """Barra di stato per l'applicazione."""
    
    def __init__(self, parent):
        super().__init__(parent)
        
        self.status_text = tk.StringVar(value="Pronto")
        
        # Crea la label per lo status
        self.status_label = ttk.Label(self, textvariable=self.status_text, relief='sunken')
        self.status_label.pack(side='left', fill='x', expand=True, padx=(5, 0))
        
        # Progress bar (nascosta di default)
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(self, variable=self.progress_var, length=200)
    
    def set_status(self, message: str):
        """Imposta il messaggio di stato."""
        self.status_text.set(message)
    
    def show_progress(self, show: bool = True):
        """Mostra o nasconde la progress bar."""
        if show:
            self.progress_bar.pack(side='right', padx=(0, 5))
        else:
            self.progress_bar.pack_forget()
    
    def set_progress(self, value: float):
        """Imposta il valore della progress bar (0-100)."""
        self.progress_var.set(value)
    
    def start_indeterminate_progress(self):
        """Avvia la progress bar in modalità indeterminata."""
        self.progress_bar.configure(mode='indeterminate')
        self.progress_bar.start(10)
        self.show_progress(True)
    
    def stop_progress(self):
        """Ferma la progress bar."""
        self.progress_bar.stop()
        self.progress_bar.configure(mode='determinate')
        self.show_progress(False) 