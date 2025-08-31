# Codesys XML Converter

Convertitore di progetti Codesys in formato XML con interfaccia grafica opzionale.

## Struttura del Progetto

```
├── backend/                 # Logica di conversione (utilizzabile come servizio)
│   ├── __init__.py
│   ├── codesys_parser.py   # Parser principale per progetti Codesys
│   ├── xml_exporter.py     # Esportatore XML
│   ├── models.py           # Modelli dati per POU, configurazioni, etc.
│   └── converter_service.py # Servizio backend
├── frontend/               # Interfaccia grafica
│   ├── __init__.py
│   ├── gui_main.py        # Finestra principale
│   └── gui_components.py  # Componenti UI
├── tests/                 # Test unitari
├── examples/              # Esempi di utilizzo
├── requirements.txt
└── main.py               # Entry point principale
```

## Installazione

```bash
pip install -r requirements.txt
```

## Utilizzo

### Con interfaccia grafica
```bash
python main.py --gui
```

### Come servizio (senza UI)
```python
from backend.converter_service import CodesysConverterService

service = CodesysConverterService()
result = service.convert_project("/path/to/codesys/project")
```

## Scenari di Utilizzo

### 📋 Scenario 1: File XML di Codesys
✅ **Funziona immediatamente**
```bash
python main.py project.xml -o output/
```

### 📋 Scenario 2: File .project binario CON Codesys installato
✅ **Conversione automatica tramite API**
1. Installa pywin32: `pip install pywin32`
2. Il convertitore usa automaticamente le API Codesys
```bash
python main.py project.project -o output/
```

### 📋 Scenario 3: File .project binario SENZA Codesys
⚠️ **Richiede export manuale**
1. Apri il progetto in Codesys
2. File → Export → PLCOpenXML...
3. Usa il file XML esportato

## Funzionalità

### 🎯 Funzionalità Principali
- ✅ **Parsing di progetti Codesys** (.project, .pro, .xml)
- ✅ **Estrazione di POU** (Program Organization Units)
- ✅ **Estrazione di configurazioni** I/O e task
- ✅ **Estrazione di variabili** globali e locali
- ✅ **Esportazione XML** strutturata e formattata
- ✅ **Interfaccia grafica** intuitiva
- ✅ **API di servizio** per integrazione automatica

### 🔌 Integrazione API Codesys (NOVITÀ!)
- ✅ **Supporto file proprietari** (.project binari)
- ✅ **Conversione automatica** tramite API Codesys
- ✅ **Nessun export manuale** necessario
- ✅ **Batch processing** di progetti binari

## Requisiti

### Requisiti Base
- Python 3.7+
- lxml (installazione automatica)

### Per File Proprietari Codesys (Opzionale)
- **Codesys Development System** installato
- **pywin32** (pip install pywin32)
- Le API permettono di convertire automaticamente file .project binari 