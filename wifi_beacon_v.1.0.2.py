import os
import subprocess
import re
import tkinter as tk
from tkinter import ttk, messagebox
import winsound
from collections import deque
from datetime import datetime

# Store last 3 readings to smooth out signal jumps
history = deque(maxlen=3)
sound_enabled = True
current_avg_signal = 0
current_ssid = "Disconnected"

def get_wifi_signal():
    try:
        output = subprocess.check_output(
            ["netsh", "wlan", "show", "interfaces"], 
            text=True, 
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        ssid_match = re.search(r"^\s*SSID\s*:\s*(.+)$", output, re.MULTILINE)
        signal_match = re.search(r"^\s*Signal\s*:\s*(\d+)%", output, re.MULTILINE)
        
        if ssid_match and signal_match:
            return ssid_match.group(1).strip(), int(signal_match.group(1))
    except Exception:
        pass
    return "Disconnected", 0

def toggle_sound():
    global sound_enabled
    sound_enabled = not sound_enabled
    btn_sound.config(text=f"Beacon Beep: {'ON' if sound_enabled else 'OFF'}")

def capture_reading():
    room = combo_room.get().strip() or "Unnamed Room"
    timestamp = datetime.now().strftime("%H:%M:%S")
    approx_dbm = int((current_avg_signal / 2) - 100) if current_avg_signal > 0 else -100
    
    entry = f"[{timestamp}] {room}: {current_avg_signal}% (~{approx_dbm} dBm)"
    listbox_log.insert(0, entry)

def clear_log():
    listbox_log.delete(0, tk.END)

def export_log():
    entries = listbox_log.get(0, tk.END)
    if not entries:
        messagebox.showinfo("Nothing to Export", "Capture at least one room reading before exporting.")
        return

    # Save in the exact folder where this script is located
    app_dir = os.path.dirname(os.path.abspath(__file__))
    date_str = datetime.now().strftime("%Y-%m-%d")
    filename = f"{date_str}.txt"
    filepath = os.path.join(app_dir, filename)

    # Write entries in chronological order (oldest to newest)
    with open(filepath, "a", encoding="utf-8") as f:
        f.write(f"--- Wi-Fi Readings ({date_str} | Network: {current_ssid}) ---\n")
        for line in reversed(entries):
            f.write(line + "\n")
        f.write("\n")

    messagebox.showinfo("Export Successful", f"Saved readings to:\n{filepath}")

def update_meter():
    global current_avg_signal, current_ssid
    current_ssid, raw_signal = get_wifi_signal()
    history.append(raw_signal)
    current_avg_signal = int(sum(history) / len(history))

    # Update text and bar width
    lbl_ssid.config(text=f"Network: {current_ssid}")
    lbl_percent.config(text=f"{current_avg_signal}%")
    canvas.coords(bar, 0, 0, current_avg_signal * 3, 35)

    # Change color and beep delay based on signal strength
    if current_avg_signal >= 75:
        color, delay, freq = "#2ecc71", 250, 1000
    elif current_avg_signal >= 50:
        color, delay, freq = "#f1c40f", 600, 800
    elif current_avg_signal > 0:
        color, delay, freq = "#e74c3c", 1200, 600
    else:
        color, delay, freq = "#95a5a6", 1500, 0

    canvas.itemconfig(bar, fill=color)

    if sound_enabled and freq > 0:
        winsound.Beep(freq, 80)

    root.after(delay, update_meter)

# --- Build the App Window ---
root = tk.Tk()
root.title("Wi-Fi Beacon & Room Logger")
root.geometry("380x440")
root.resizable(False, False)

lbl_ssid = tk.Label(root, text="Scanning...", font=("Segoe UI", 10))
lbl_ssid.pack(pady=(12, 2))

lbl_percent = tk.Label(root, text="0%", font=("Segoe UI", 26, "bold"))
lbl_percent.pack()

canvas = tk.Canvas(root, width=300, height=35, bg="#ecf0f1", highlightthickness=1)
canvas.pack(pady=8)
bar = canvas.create_rectangle(0, 0, 0, 35, fill="#2ecc71", width=0)

btn_sound = tk.Button(root, text="Beacon Beep: ON", command=toggle_sound)
btn_sound.pack(pady=4)

# --- Room Logger Section ---
frame_logger = tk.Frame(root)
frame_logger.pack(pady=(12, 5), padx=20, fill="x")

tk.Label(frame_logger, text="Select or type room name:", font=("Segoe UI", 9, "bold")).pack(anchor="w")

frame_controls = tk.Frame(frame_logger)
frame_controls.pack(fill="x", pady=4)

rooms = ["Living Room", "Bedroom", "Kitchen", "Office", "Bathroom", "Hallway", "Patio"]
combo_room = ttk.Combobox(frame_controls, values=rooms, width=22)
combo_room.set("Living Room")
combo_room.pack(side="left", padx=(0, 8))

btn_capture = tk.Button(frame_controls, text="Capture Reading", command=capture_reading, bg="#3498db", fg="white", font=("Segoe UI", 9, "bold"))
btn_capture.pack(side="left")

listbox_log = tk.Listbox(root, height=7, width=48, font=("Consolas", 9))
listbox_log.pack(pady=5, padx=20)

# --- Bottom Action Buttons ---
frame_bottom = tk.Frame(root)
frame_bottom.pack(pady=(2, 10))

btn_export = tk.Button(frame_bottom, text="Export to File", command=export_log, bg="#2ecc71", fg="white", font=("Segoe UI", 9, "bold"), padx=10)
btn_export.pack(side="left", padx=6)

btn_clear = tk.Button(frame_bottom, text="Clear Log", command=clear_log, font=("Segoe UI", 9), padx=10)
btn_clear.pack(side="left", padx=6)

update_meter()
root.mainloop()
