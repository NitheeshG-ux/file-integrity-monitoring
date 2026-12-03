# File Integrity Monitoring

A Python desktop application that monitors folders in real time to detect created, modified, or deleted files using SHA-256 hashing, records tamper-evident hash-chained audit logs, announces voice alerts, and displays live activity charts.

## Features

- **Real-Time Folder Monitoring**: Uses `watchdog` to track file creations, modifications, and deletions recursively.
- **SHA-256 Baseline Verification**: Generates and updates a `baseline.json` file containing SHA-256 hashes of monitored files.
- **Tamper-Evident Audit Log**: Appends every detected event to `blockchain_log.json` as a hash-chained block (`index`, `timestamp`, `event`, `prev_hash`, `hash`).
- **Voice Alerts**: Speaks real-time audio notifications for file events using `pyttsx3`.
- **GUI & Live Charts**: Built with `tkinter` for folder selection, monitoring controls, scrolling event logs, and an embedded `matplotlib` bar chart.

## Tech Stack

- **Language**: Python
- **GUI**: Tkinter (`tkinter`, `scrolledtext`, `filedialog`, `messagebox`)
- **File Monitoring**: `watchdog`
- **Hashing & Logging**: `hashlib` (SHA-256), `json`
- **Text-to-Speech**: `pyttsx3`
- **Visualization**: `matplotlib`

## Getting Started

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the Application

```bash
python main.py
```

### 3. Usage

1. Click **Select Folder** to choose the directory you want to monitor.
2. Click **Start Monitoring** to create/load the baseline and watch for changes.
3. View live logs, listen for voice alerts, and track event counts on the bar graph.
4. Click **Stop Monitoring** when finished.

## License

This project is licensed under the [MIT License](LICENSE).
