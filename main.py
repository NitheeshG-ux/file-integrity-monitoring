import hashlib
import json
import os
import threading
import time
import tkinter as tk
from tkinter import filedialog, scrolledtext, messagebox

import pyttsx3
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

BASELINE_FILE = "baseline.json"
BLOCKCHAIN_FILE = "blockchain_log.json"


# ========================= HASH FUNCTION ===========================
def get_file_hash(path):
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except:
        return None


# ========================= BASELINE ================================
def create_baseline(folder):
    baseline = {}
    for root, dirs, files in os.walk(folder):
        for file in files:
            path = os.path.join(root, file)
            baseline[path] = get_file_hash(path)

    with open(BASELINE_FILE, "w", encoding="utf-8") as f:
        json.dump(baseline, f, indent=4)
    return baseline


def load_baseline(folder):
    if not os.path.exists(BASELINE_FILE):
        return create_baseline(folder)

    with open(BASELINE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


# ========================= BLOCKCHAIN LOG ==========================
def load_blockchain():
    if os.path.exists(BLOCKCHAIN_FILE):
        with open(BLOCKCHAIN_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_blockchain(chain):
    with open(BLOCKCHAIN_FILE, "w", encoding="utf-8") as f:
        json.dump(chain, f, indent=4)


def add_block(event_msg):
    chain = load_blockchain()
    prev_hash = chain[-1]["hash"] if chain else "0"
    index = len(chain) + 1
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    block_string = f"{index}{timestamp}{event_msg}{prev_hash}"
    block_hash = hashlib.sha256(block_string.encode()).hexdigest()

    block = {
        "index": index,
        "timestamp": timestamp,
        "event": event_msg,
        "prev_hash": prev_hash,
        "hash": block_hash
    }
    chain.append(block)
    save_blockchain(chain)


# ======================= EVENT HANDLER =============================
class IntegrityHandler(FileSystemEventHandler):
    def __init__(self, baseline, gui_log, gui_update_graph):
        self.baseline = baseline
        self.gui_log = gui_log
        self.gui_update_graph = gui_update_graph

        # Activity counters
        self.created_count = 0
        self.modified_count = 0
        self.deleted_count = 0

        # Voice engine
        self.engine = pyttsx3.init()
        self.engine.setProperty('rate', 170)

        # Female voice selection
        voices = self.engine.getProperty('voices')
        for v in voices:
            if "female" in v.name.lower():
                self.engine.setProperty('voice', v.id)
                break

    def announce(self, msg):
        self.engine.say(msg)
        self.engine.runAndWait()

    def update_log(self, msg):
        self.gui_log.insert(tk.END, msg + "\n")
        self.gui_log.see(tk.END)

    def save_baseline(self):
        with open(BASELINE_FILE, "w", encoding="utf-8") as f:
            json.dump(self.baseline, f, indent=4)

    def on_modified(self, event):
        if event.is_directory: return

        new_hash = get_file_hash(event.src_path)
        if event.src_path in self.baseline and new_hash != self.baseline[event.src_path]:
            msg = f"⚠ File Modified: {event.src_path}"
            self.update_log(msg)
            self.announce("Warning! A file was modified.")
            add_block(msg)

            self.modified_count += 1
            self.gui_update_graph(self.created_count, self.modified_count, self.deleted_count)
            self.baseline[event.src_path] = new_hash
            self.save_baseline()

    def on_created(self, event):
        if event.is_directory: return

        msg = f"➕ New File: {event.src_path}"
        self.update_log(msg)
        self.announce("New file created.")
        add_block(msg)

        self.created_count += 1
        self.gui_update_graph(self.created_count, self.modified_count, self.deleted_count)
        self.baseline[event.src_path] = get_file_hash(event.src_path)
        self.save_baseline()

    def on_deleted(self, event):
        if event.is_directory: return

        msg = f"❌ File Deleted: {event.src_path}"
        self.update_log(msg)
        self.announce("Alert! A file was deleted.")
        add_block(msg)

        self.deleted_count += 1
        self.gui_update_graph(self.created_count, self.modified_count, self.deleted_count)
        if event.src_path in self.baseline:
            del self.baseline[event.src_path]
            self.save_baseline()


# ======================= GUI INTERFACE =============================
class FIM_GUI:
    def __init__(self):
        self.window = tk.Tk()
        self.window.title("File Integrity Monitor - GUI + Voice + Graphs")
        self.window.geometry("900x650")

        self.folder_to_monitor = ""
        self.observer = None

        # Folder selection
        tk.Button(self.window, text="Select Folder", width=20, command=self.select_folder).pack(pady=10)
        self.folder_label = tk.Label(self.window, text="No folder selected", fg="blue")
        self.folder_label.pack()

        # Start & Stop buttons
        tk.Button(self.window, text="Start Monitoring", width=20, bg="green", fg="white",
                  command=self.start_monitoring).pack(pady=5)
        tk.Button(self.window, text="Stop Monitoring", width=20, bg="red", fg="white",
                  command=self.stop_monitoring).pack(pady=5)

        # Log box
        self.log_box = scrolledtext.ScrolledText(self.window, width=80, height=12)
        self.log_box.pack(pady=10)

        # Graph setup (narrower)
        self.figure = Figure(figsize=(3.5, 2.5), dpi=100)
        self.ax = self.figure.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.figure, self.window)
        self.canvas.get_tk_widget().pack(pady=10)
        self.value_labels = []

        self.update_graph(0, 0, 0)

    # ------------------- GUI FUNCTIONS -------------------
    def select_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.folder_to_monitor = folder
            self.folder_label.config(text=f"Selected Folder: {folder}")

    def start_monitoring(self):
        if not self.folder_to_monitor:
            messagebox.showerror("Error", "Please select a folder.")
            return

        baseline = load_baseline(self.folder_to_monitor)
        handler = IntegrityHandler(baseline, self.log_box, self.update_graph)

        self.observer = Observer()
        self.observer.schedule(handler, self.folder_to_monitor, recursive=True)

        thread = threading.Thread(target=self.observer.start)
        thread.daemon = True
        thread.start()

        self.log_box.insert(tk.END, "🔍 Monitoring Started...\n")

    def stop_monitoring(self):
        if self.observer:
            self.observer.stop()
            self.observer.join()
            self.observer = None
            self.log_box.insert(tk.END, "🛑 Monitoring Stopped\n")

    def update_graph(self, created, modified, deleted):
        self.ax.clear()
        labels = ["Created", "Modified", "Deleted"]
        values = [created, modified, deleted]
        bars = self.ax.bar(labels, values, color=['green','orange','red'])
        self.ax.set_title("File System Events")

        # Add numeric labels above bars
        for bar, val in zip(bars, values):
            self.ax.text(bar.get_x() + bar.get_width()/2, val + 0.1, str(val), ha='center', va='bottom')

        self.canvas.draw()

    def run(self):
        self.window.mainloop()


# ======================= START APP =============================
if __name__ == "__main__":
    app = FIM_GUI()
    app.run()
