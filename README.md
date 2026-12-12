# ConsoleLang GUI beta

ConsoleLang GUI is a simplified, cross-platform, graphical terminal controller built entirely in Python. It acts as a bridge between human-friendly commands and the native, often cryptic, terminal commands of **Windows, macOS, and Linux**.

Instead of memorizing `taskkill /f /t /im`, `systemctl poweroff`, or `pmset sleepnow`, you simply type `kill`, `shutdown`, or `sleep`. The application detects your operating system and translates your input into the correct native command.

## ✨ Features

- **Cross-Platform**: Fully supports Windows, macOS, and Linux (Ubuntu, etc.).
- **Universal Command Translation**: Type Linux commands (like `ls`, `rm`, `cd`) on Windows, or Windows commands (like `dir`, `del`) on Linux, and the app will automatically translate them.
- **Interactive GUI**: A clean, high-DPI aware interface with a built-in terminal output console.
- **Command Dictionary**: A scrollable side panel with tooltips. Hover over any command to see its usage, or click to auto-fill it into the input box.
- **Session-Based Security**: Protect destructive commands (like `shutdown`, `remove`, `kill`) with a password.
- **Safety Confirmation**: A popup window requires you to confirm every action before it executes, preventing accidental commands.

## 🛠️ Requirements

- **Python 3.7+**
- **Tkinter** (Included by default in standard Python distributions for Windows and macOS. On Linux, you may need to install it via `sudo apt install python3-tk`).

## 🚀 How to Run

1. Download the `consolelang_gui.py` file.
2. Open your terminal (or Command Prompt).
3. Run the script:
   ```bash
   python consolelang_gui.py
