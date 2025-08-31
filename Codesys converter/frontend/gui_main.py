"""
Interfaccia grafica principale per il convertitore Codesys.
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
from pathlib import Path
import json
from typing import Optional

from backend.converter_service import CodesysConverterService, ConversionOptions
from backend.models import POUType
from .gui_components import (
    FileSelectFrame, DirectorySelectFrame, CheckboxGroup, ProgressDialog,
    ProjectInfoFrame, FilterFrame, StatusBar
)


class CodesysConverterGUI:
    """Interfaccia grafica principale per il convertitore Codesys."""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Codesys XML Converter v1.0")
        self.root.geometry("900x700")
        self.root.minsize(800, 600)
        
        # Servizio backend
        self.converter_service = CodesysConverterService()
        self.current_project_info = None
        
        # Configurazione
        self.config_file = "converter_config.json"
        
        self._setup_ui()
        self._load_last_configuration()
    
    def _setup_ui(self):
        """Configura l'interfaccia utente."""
        # Menu
        self._create_menu()
        
        # Layout principale
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        # Notebook per le tab
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill='both', expand=True)
        
        # Tab 1: Selezione progetto e opzioni base
        self.main_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.main_tab, text="Progetto e Opzioni")
        self._setup_main_tab()
        
        # Tab 2: Opzioni avanzate e filtri
        self.advanced_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.advanced_tab, text="Opzioni Avanzate")
        self._setup_advanced_tab()
        
        # Tab 3: Risultati
        self.results_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.results_tab, text="Risultati")
        self._setup_results_tab()
        
        # Status bar
        self.status_bar = StatusBar(self.root)
        self.status_bar.pack(fill='x', side='bottom')
    
    def _create_menu(self):
        """Crea la barra dei menu."""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # Menu File
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Carica Progetto...", command=self._load_project_dialog)
        file_menu.add_separator()
        file_menu.add_command(label="Salva Configurazione...", command=self._save_config_dialog)
        file_menu.add_command(label="Carica Configurazione...", command=self._load_config_dialog)
        file_menu.add_separator()
        file_menu.add_command(label="Esci", command=self.root.quit)
        
        # Menu Strumenti
        tools_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Strumenti", menu=tools_menu)
        tools_menu.add_command(label="Reset Configurazione", command=self._reset_configuration)
        tools_menu.add_command(label="Apri Directory Output", command=self._open_output_directory)
        
        # Menu Aiuto
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Aiuto", menu=help_menu)
        help_menu.add_command(label="Informazioni", command=self._show_about)
    
    def _setup_main_tab(self):
        """Configura la tab principale."""
        # Frame per la selezione del progetto
        project_frame = ttk.LabelFrame(self.main_tab, text="Selezione Progetto")
        project_frame.pack(fill='x', padx=10, pady=5)
        
        # Selezione file di progetto
        file_types = [
            ("File Codesys", "*.project *.pro *.xml"),
            ("File Project", "*.project"),
            ("File Pro", "*.pro"),
            ("File XML", "*.xml"),
            ("Tutti i file", "*.*")
        ]
        
        self.file_selector = FileSelectFrame(
            project_frame, 
            "File di progetto:", 
            file_types,
            self._on_project_selected
        )
        self.file_selector.pack(fill='x', padx=10, pady=10)
        
        # Informazioni progetto
        self.project_info_frame = ProjectInfoFrame(self.main_tab)
        self.project_info_frame.pack(fill='x', padx=10, pady=5)
        
        # Opzioni di esportazione
        export_frame = ttk.LabelFrame(self.main_tab, text="Opzioni di Esportazione")
        export_frame.pack(fill='x', padx=10, pady=5)
        
        export_options = {
            'export_pous': 'Esporta POU (Program Organization Units)',
            'export_configurations': 'Esporta Configurazioni I/O',
            'export_global_variables': 'Esporta Variabili Globali',
            'export_libraries': 'Esporta Librerie',
            'export_metadata': 'Esporta Metadati del Progetto'
        }
        
        self.export_checkboxes = CheckboxGroup(export_frame, "", export_options)
        self.export_checkboxes.pack(fill='x', padx=10, pady=10)
        
        # Output
        output_frame = ttk.LabelFrame(self.main_tab, text="Destinazione Output")
        output_frame.pack(fill='x', padx=10, pady=5)
        
        # Directory di output
        self.output_selector = DirectorySelectFrame(
            output_frame,
            "Directory di output:",
            self._on_output_directory_selected
        )
        self.output_selector.pack(fill='x', padx=10, pady=10)
        
        # Nome file e opzioni
        output_options_frame = ttk.Frame(output_frame)
        output_options_frame.pack(fill='x', padx=10, pady=(0, 10))
        
        ttk.Label(output_options_frame, text="Nome file:").grid(row=0, column=0, sticky='w')
        self.filename_entry = ttk.Entry(output_options_frame, width=30)
        self.filename_entry.grid(row=0, column=1, sticky='ew', padx=(10, 20))
        
        self.separate_files_var = tk.BooleanVar()
        ttk.Checkbutton(
            output_options_frame, 
            text="Crea file separati per ogni tipo di elemento",
            variable=self.separate_files_var
        ).grid(row=0, column=2, sticky='w')
        
        output_options_frame.grid_columnconfigure(1, weight=1)
        
        # Bottoni di azione
        action_frame = ttk.Frame(self.main_tab)
        action_frame.pack(fill='x', padx=10, pady=10)
        
        ttk.Button(
            action_frame, 
            text="Converti in XML", 
            command=self._start_conversion,
            style='Accent.TButton'
        ).pack(side='right', padx=(10, 0))
        
        ttk.Button(
            action_frame, 
            text="Anteprima", 
            command=self._preview_conversion
        ).pack(side='right')
    
    def _setup_advanced_tab(self):
        """Configura la tab delle opzioni avanzate."""
        # Opzioni di parsing
        parse_frame = ttk.LabelFrame(self.advanced_tab, text="Opzioni di Parsing")
        parse_frame.pack(fill='x', padx=10, pady=5)
        
        parse_options = {
            'parse_pous': 'Analizza POU',
            'parse_configurations': 'Analizza Configurazioni',
            'parse_global_variables': 'Analizza Variabili Globali',
            'parse_libraries': 'Analizza Librerie',
            'parse_metadata': 'Analizza Metadati'
        }
        
        self.parse_checkboxes = CheckboxGroup(parse_frame, "", parse_options)
        self.parse_checkboxes.pack(fill='x', padx=10, pady=10)
        
        # Filtri
        self.filter_frame = FilterFrame(self.advanced_tab)
        self.filter_frame.pack(fill='x', padx=10, pady=5)
        
        # Opzioni di formattazione
        format_frame = ttk.LabelFrame(self.advanced_tab, text="Opzioni di Formattazione")
        format_frame.pack(fill='x', padx=10, pady=5)
        
        self.format_output_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            format_frame,
            text="Formatta output XML (indentazione e spazi)",
            variable=self.format_output_var
        ).pack(anchor='w', padx=10, pady=10)
    
    def _setup_results_tab(self):
        """Configura la tab dei risultati."""
        # Area di testo per i risultati
        results_frame = ttk.LabelFrame(self.results_tab, text="Log di Conversione")
        results_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        # Text widget con scrollbar
        text_frame = ttk.Frame(results_frame)
        text_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        self.results_text = tk.Text(text_frame, wrap='word', state='disabled')
        scrollbar = ttk.Scrollbar(text_frame, orient='vertical', command=self.results_text.yview)
        self.results_text.configure(yscrollcommand=scrollbar.set)
        
        self.results_text.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        # Frame per azioni sui risultati
        results_actions_frame = ttk.Frame(self.results_tab)
        results_actions_frame.pack(fill='x', padx=10, pady=5)
        
        ttk.Button(
            results_actions_frame,
            text="Pulisci Log",
            command=self._clear_results
        ).pack(side='left')
        
        ttk.Button(
            results_actions_frame,
            text="Salva Log...",
            command=self._save_log
        ).pack(side='left', padx=(10, 0))
        
        ttk.Button(
            results_actions_frame,
            text="Apri File di Output",
            command=self._open_output_files
        ).pack(side='right')
    
    def _on_project_selected(self, filename: str):
        """Callback per quando viene selezionato un progetto."""
        self.status_bar.set_status("Caricamento informazioni progetto...")
        
        try:
            # Ottieni informazioni sul progetto
            project_info = self.converter_service.get_project_info(filename)
            self.current_project_info = project_info
            
            # Aggiorna l'interfaccia
            self.project_info_frame.update_info(project_info)
            
            # Imposta directory di output di default
            project_path = Path(filename)
            default_output = project_path.parent / "xml_export"
            self.output_selector.set_directory(str(default_output))
            
            # Imposta nome file di default
            self.filename_entry.delete(0, tk.END)
            self.filename_entry.insert(0, project_info.get('name', project_path.stem))
            
            self.status_bar.set_status(f"Progetto caricato: {project_info.get('name', 'Unknown')}")
            
        except Exception as e:
            self.project_info_frame.clear_info()
            self.current_project_info = None
            messagebox.showerror("Errore", f"Impossibile caricare il progetto:\n{str(e)}")
            self.status_bar.set_status("Errore nel caricamento del progetto")
    
    def _on_output_directory_selected(self, directory: str):
        """Callback per quando viene selezionata la directory di output."""
        self.status_bar.set_status(f"Directory di output: {directory}")
    
    def _load_project_dialog(self):
        """Apre il dialog per caricare un progetto."""
        file_types = [
            ("File Codesys", "*.project *.pro *.xml"),
            ("File Project", "*.project"),
            ("File Pro", "*.pro"),
            ("File XML", "*.xml"),
            ("Tutti i file", "*.*")
        ]
        
        filename = filedialog.askopenfilename(
            title="Seleziona file di progetto Codesys",
            filetypes=file_types
        )
        
        if filename:
            self.file_selector.set_file(filename)
            self._on_project_selected(filename)
    
    def _get_conversion_options(self) -> ConversionOptions:
        """Crea un oggetto ConversionOptions dalle impostazioni dell'interfaccia."""
        options = ConversionOptions()
        
        # Opzioni di parsing
        parse_values = self.parse_checkboxes.get_values()
        options.parse_pous = parse_values.get('parse_pous', True)
        options.parse_configurations = parse_values.get('parse_configurations', True)
        options.parse_global_variables = parse_values.get('parse_global_variables', True)
        options.parse_libraries = parse_values.get('parse_libraries', True)
        options.parse_metadata = parse_values.get('parse_metadata', True)
        
        # Opzioni di esportazione
        export_values = self.export_checkboxes.get_values()
        options.export_pous = export_values.get('export_pous', True)
        options.export_configurations = export_values.get('export_configurations', True)
        options.export_global_variables = export_values.get('export_global_variables', True)
        options.export_libraries = export_values.get('export_libraries', True)
        options.export_metadata = export_values.get('export_metadata', True)
        
        # Filtri
        pou_type_filters = self.filter_frame.get_pou_type_filters()
        if pou_type_filters:
            options.pou_types_filter = [POUType(t) for t in pou_type_filters if hasattr(POUType, t.upper())]
        
        options.pou_names_filter = self.filter_frame.get_pou_name_filters()
        
        # Output
        options.output_directory = self.output_selector.get_selected_directory()
        options.output_filename = self.filename_entry.get().strip()
        options.separate_files = self.separate_files_var.get()
        options.format_output = self.format_output_var.get()
        
        return options
    
    def _start_conversion(self):
        """Avvia la conversione in un thread separato."""
        project_file = self.file_selector.get_selected_file()
        
        if not project_file:
            messagebox.showwarning("Attenzione", "Seleziona prima un file di progetto")
            return
        
        if not self.output_selector.get_selected_directory():
            messagebox.showwarning("Attenzione", "Seleziona una directory di output")
            return
        
        # Disabilita l'interfaccia durante la conversione
        self._set_ui_enabled(False)
        self.status_bar.start_indeterminate_progress()
        
        # Avvia la conversione in un thread separato
        options = self._get_conversion_options()
        conversion_thread = threading.Thread(
            target=self._perform_conversion,
            args=(project_file, options)
        )
        conversion_thread.daemon = True
        conversion_thread.start()
    
    def _perform_conversion(self, project_file: str, options: ConversionOptions):
        """Esegue la conversione (da eseguire in un thread separato)."""
        try:
            # Log inizio conversione
            self._add_to_log(f"Inizio conversione: {project_file}")
            self._add_to_log(f"Directory output: {options.output_directory}")
            
            # Esegui conversione
            result = self.converter_service.convert_project(project_file, options)
            
            # Aggiorna UI nel thread principale
            self.root.after(0, self._conversion_completed, result)
            
        except Exception as e:
            error_msg = f"Errore durante la conversione: {str(e)}"
            self.root.after(0, self._conversion_failed, error_msg)
    
    def _conversion_completed(self, result):
        """Chiamata quando la conversione è completata."""
        self._set_ui_enabled(True)
        self.status_bar.stop_progress()
        
        if result.success:
            self.status_bar.set_status("Conversione completata con successo")
            self._add_to_log("=== CONVERSIONE COMPLETATA ===")
            self._add_to_log(f"Tempo di conversione: {result.conversion_time:.2f} secondi")
            self._add_to_log(f"File di output generati: {len(result.output_files)}")
            
            for output_file in result.output_files:
                self._add_to_log(f"  - {output_file}")
            
            # Mostra summary
            if result.summary:
                self._add_to_log("\n=== RIEPILOGO ===")
                self._add_to_log(f"Progetto: {result.summary.get('project_name', 'Unknown')}")
                self._add_to_log(f"POU totali: {result.summary.get('total_pous', 0)}")
                self._add_to_log(f"Configurazioni: {result.summary.get('total_configurations', 0)}")
                self._add_to_log(f"Variabili globali: {result.summary.get('total_global_variables', 0)}")
            
            # Passa alla tab dei risultati
            self.notebook.select(self.results_tab)
            
            messagebox.showinfo(
                "Successo", 
                f"Conversione completata!\n\nFile generati: {len(result.output_files)}\n"
                f"Tempo: {result.conversion_time:.2f} secondi"
            )
        else:
            self.status_bar.set_status("Conversione fallita")
            self._add_to_log("=== CONVERSIONE FALLITA ===")
            
            for error in result.errors:
                self._add_to_log(f"ERRORE: {error}")
            
            messagebox.showerror("Errore", f"Conversione fallita:\n{'; '.join(result.errors)}")
    
    def _conversion_failed(self, error_msg: str):
        """Chiamata quando la conversione fallisce."""
        self._set_ui_enabled(True)
        self.status_bar.stop_progress()
        self.status_bar.set_status("Errore durante la conversione")
        
        self._add_to_log(f"=== ERRORE ===")
        self._add_to_log(error_msg)
        
        messagebox.showerror("Errore", error_msg)
    
    def _preview_conversion(self):
        """Mostra un'anteprima della conversione."""
        project_file = self.file_selector.get_selected_file()
        
        if not project_file:
            messagebox.showwarning("Attenzione", "Seleziona prima un file di progetto")
            return
        
        options = self._get_conversion_options()
        
        preview_text = f"""
=== ANTEPRIMA CONVERSIONE ===

File di progetto: {project_file}
Directory di output: {options.output_directory or '[Non specificata]'}
Nome file: {options.output_filename or '[Auto]'}
File separati: {'Sì' if options.separate_files else 'No'}

Opzioni di parsing:
- POU: {'✓' if options.parse_pous else '✗'}
- Configurazioni: {'✓' if options.parse_configurations else '✗'}
- Variabili globali: {'✓' if options.parse_global_variables else '✗'}
- Librerie: {'✓' if options.parse_libraries else '✗'}
- Metadati: {'✓' if options.parse_metadata else '✗'}

Opzioni di esportazione:
- POU: {'✓' if options.export_pous else '✗'}
- Configurazioni: {'✓' if options.export_configurations else '✗'}
- Variabili globali: {'✓' if options.export_global_variables else '✗'}
- Librerie: {'✓' if options.export_libraries else '✗'}
- Metadati: {'✓' if options.export_metadata else '✗'}

Filtri POU:
- Tipi: {', '.join([t.value for t in options.pou_types_filter]) if options.pou_types_filter else 'Tutti'}
- Nomi: {', '.join(options.pou_names_filter) if options.pou_names_filter else 'Tutti'}

Formattazione output: {'✓' if options.format_output else '✗'}
"""
        
        # Mostra in una finestra separata
        preview_window = tk.Toplevel(self.root)
        preview_window.title("Anteprima Conversione")
        preview_window.geometry("500x600")
        preview_window.transient(self.root)
        
        text_widget = tk.Text(preview_window, wrap='word', state='disabled')
        scrollbar = ttk.Scrollbar(preview_window, orient='vertical', command=text_widget.yview)
        text_widget.configure(yscrollcommand=scrollbar.set)
        
        text_widget.config(state='normal')
        text_widget.insert('1.0', preview_text)
        text_widget.config(state='disabled')
        
        text_widget.pack(side='left', fill='both', expand=True, padx=(10, 0), pady=10)
        scrollbar.pack(side='right', fill='y', padx=(0, 10), pady=10)
    
    def _set_ui_enabled(self, enabled: bool):
        """Abilita/disabilita l'interfaccia utente."""
        state = 'normal' if enabled else 'disabled'
        
        # Disabilita/abilita i componenti principali
        for widget in [self.export_checkboxes, self.parse_checkboxes]:
            if enabled:
                widget.enable_all()
            else:
                widget.disable_all()
    
    def _add_to_log(self, message: str):
        """Aggiunge un messaggio al log dei risultati."""
        self.results_text.config(state='normal')
        self.results_text.insert(tk.END, f"{message}\n")
        self.results_text.see(tk.END)
        self.results_text.config(state='disabled')
    
    def _clear_results(self):
        """Pulisce il log dei risultati."""
        self.results_text.config(state='normal')
        self.results_text.delete('1.0', tk.END)
        self.results_text.config(state='disabled')
    
    def _save_log(self):
        """Salva il log in un file."""
        filename = filedialog.asksaveasfilename(
            title="Salva log",
            defaultextension=".txt",
            filetypes=[("File di testo", "*.txt"), ("Tutti i file", "*.*")]
        )
        
        if filename:
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(self.results_text.get('1.0', tk.END))
                messagebox.showinfo("Successo", f"Log salvato in: {filename}")
            except Exception as e:
                messagebox.showerror("Errore", f"Impossibile salvare il log:\n{str(e)}")
    
    def _open_output_files(self):
        """Apre i file di output nell'explorer."""
        last_result = self.converter_service.get_last_result()
        if last_result and last_result.output_files:
            try:
                import subprocess
                import sys
                
                for output_file in last_result.output_files[:3]:  # Limita a 3 file
                    if Path(output_file).exists():
                        if sys.platform.startswith('win'):
                            subprocess.run(['explorer', '/select,', output_file])
                        elif sys.platform.startswith('darwin'):
                            subprocess.run(['open', '-R', output_file])
                        else:
                            subprocess.run(['xdg-open', str(Path(output_file).parent)])
                        break
            except Exception as e:
                messagebox.showerror("Errore", f"Impossibile aprire i file:\n{str(e)}")
        else:
            messagebox.showwarning("Attenzione", "Nessun file di output da aprire")
    
    def _open_output_directory(self):
        """Apre la directory di output nell'explorer."""
        output_dir = self.output_selector.get_selected_directory()
        if output_dir and Path(output_dir).exists():
            try:
                import subprocess
                import sys
                
                if sys.platform.startswith('win'):
                    subprocess.run(['explorer', output_dir])
                elif sys.platform.startswith('darwin'):
                    subprocess.run(['open', output_dir])
                else:
                    subprocess.run(['xdg-open', output_dir])
            except Exception as e:
                messagebox.showerror("Errore", f"Impossibile aprire la directory:\n{str(e)}")
        else:
            messagebox.showwarning("Attenzione", "Directory di output non specificata o non esistente")
    
    def _save_config_dialog(self):
        """Salva la configurazione corrente."""
        filename = filedialog.asksaveasfilename(
            title="Salva configurazione",
            defaultextension=".json",
            filetypes=[("File JSON", "*.json"), ("Tutti i file", "*.*")]
        )
        
        if filename:
            try:
                options = self._get_conversion_options()
                self.converter_service.save_conversion_options(options, filename)
                messagebox.showinfo("Successo", f"Configurazione salvata in: {filename}")
            except Exception as e:
                messagebox.showerror("Errore", f"Impossibile salvare la configurazione:\n{str(e)}")
    
    def _load_config_dialog(self):
        """Carica una configurazione."""
        filename = filedialog.askopenfilename(
            title="Carica configurazione",
            filetypes=[("File JSON", "*.json"), ("Tutti i file", "*.*")]
        )
        
        if filename:
            try:
                options = self.converter_service.load_conversion_options(filename)
                if options:
                    self._apply_conversion_options(options)
                    messagebox.showinfo("Successo", "Configurazione caricata")
                else:
                    messagebox.showerror("Errore", "File di configurazione non valido")
            except Exception as e:
                messagebox.showerror("Errore", f"Impossibile caricare la configurazione:\n{str(e)}")
    
    def _apply_conversion_options(self, options: ConversionOptions):
        """Applica le opzioni di conversione all'interfaccia."""
        # Opzioni di parsing
        parse_values = {
            'parse_pous': options.parse_pous,
            'parse_configurations': options.parse_configurations,
            'parse_global_variables': options.parse_global_variables,
            'parse_libraries': options.parse_libraries,
            'parse_metadata': options.parse_metadata
        }
        self.parse_checkboxes.set_values(parse_values)
        
        # Opzioni di esportazione
        export_values = {
            'export_pous': options.export_pous,
            'export_configurations': options.export_configurations,
            'export_global_variables': options.export_global_variables,
            'export_libraries': options.export_libraries,
            'export_metadata': options.export_metadata
        }
        self.export_checkboxes.set_values(export_values)
        
        # Filtri
        if options.pou_types_filter:
            type_names = [t.value for t in options.pou_types_filter]
            self.filter_frame.set_pou_type_filters(type_names)
        
        if options.pou_names_filter:
            self.filter_frame.set_pou_name_filters(options.pou_names_filter)
        
        # Output
        if options.output_directory:
            self.output_selector.set_directory(options.output_directory)
        
        if options.output_filename:
            self.filename_entry.delete(0, tk.END)
            self.filename_entry.insert(0, options.output_filename)
        
        self.separate_files_var.set(options.separate_files)
        self.format_output_var.set(options.format_output)
    
    def _load_last_configuration(self):
        """Carica l'ultima configurazione salvata."""
        try:
            if Path(self.config_file).exists():
                options = self.converter_service.load_conversion_options(self.config_file)
                if options:
                    self._apply_conversion_options(options)
        except:
            pass  # Ignora errori nel caricamento della configurazione
    
    def _save_current_configuration(self):
        """Salva la configurazione corrente."""
        try:
            options = self._get_conversion_options()
            self.converter_service.save_conversion_options(options, self.config_file)
        except:
            pass  # Ignora errori nel salvataggio della configurazione
    
    def _reset_configuration(self):
        """Reset della configurazione ai valori di default."""
        if messagebox.askyesno("Conferma", "Vuoi ripristinare le impostazioni di default?"):
            # Reset opzioni di parsing
            parse_defaults = {k: True for k in ['parse_pous', 'parse_configurations', 
                             'parse_global_variables', 'parse_libraries', 'parse_metadata']}
            self.parse_checkboxes.set_values(parse_defaults)
            
            # Reset opzioni di esportazione
            export_defaults = {k: True for k in ['export_pous', 'export_configurations',
                              'export_global_variables', 'export_libraries', 'export_metadata']}
            self.export_checkboxes.set_values(export_defaults)
            
            # Reset filtri
            all_types = ['Program', 'Function', 'FunctionBlock', 'Method', 'Property', 'Action']
            self.filter_frame.set_pou_type_filters(all_types)
            self.filter_frame.set_pou_name_filters([])
            
            # Reset output
            self.separate_files_var.set(False)
            self.format_output_var.set(True)
            
            messagebox.showinfo("Successo", "Configurazione ripristinata ai valori di default")
    
    def _show_about(self):
        """Mostra la finestra About."""
        about_text = """
Codesys XML Converter v1.0

Convertitore di progetti Codesys in formato XML.

Funzionalità:
• Parsing completo di progetti Codesys
• Esportazione di POU, configurazioni, variabili e librerie
• Interfaccia grafica intuitiva
• Utilizzo come servizio backend
• Filtri avanzati per l'esportazione
• Supporto per file separati o unico file XML

Sviluppato con Python e Tkinter.
        """
        
        messagebox.showinfo("Informazioni", about_text.strip())
    
    def run(self):
        """Avvia l'applicazione."""
        try:
            self.root.protocol("WM_DELETE_WINDOW", self._on_closing)
            self.root.mainloop()
        except KeyboardInterrupt:
            pass
    
    def _on_closing(self):
        """Gestisce la chiusura dell'applicazione."""
        self._save_current_configuration()
        self.root.destroy()


if __name__ == "__main__":
    app = CodesysConverterGUI()
    app.run() 