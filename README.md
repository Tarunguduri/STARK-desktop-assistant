# STARK Desktop Assistant 🚀🤖

STARK is your all-in-one AI-powered desktop assistant for Windows! It helps automate tasks, boost productivity, and brings smart features to your PC. This project is open source and customizable—STARK is here to supercharge your workflow! 🌟

---

## ✨ Features
- **App Launcher**: Quickly open your favorite applications from the desktop.
- **YouTube Search & Play**: Search and play YouTube videos directly.
- **File Management**: Organize, move, and manage files with ease.
- **Voice & Text Commands**: Control STARK using your voice or text input.
- **Easy Setup & Startup Integration**: Simple installation and automatic startup with Windows.
- **Customizable Plugins**: Extend STARK’s capabilities with Python plugins.
- **Offline LLM Integration**: Smart, private AI with no internet required.

---

## 🛠️ Implementation Details

### 1. **Project Structure**
- Modular Python codebase for easy maintenance and extension.
- GUI built with Python (Tkinter or PyQt, depending on your setup).
- Plugin system for adding new features without changing core code.
- Startup integration via batch script (`start_stark.bat`).

### 2. **Key Components**
- `stark.py` / `stark_launcher.py`: Main logic and entry point.
- `stark_gui.py` & related files: Handles the graphical interface and user interactions.
- `built_in_plugins.py`: Contains built-in features like app launching and YouTube search.
- `models/`: Houses AI models for smart features (e.g., local LLMs).
- `requirements.txt` & `requirements_gui.txt`: List required Python packages.
- `.gitignore` & `LICENSE`: Keeps the repo clean and open source.

### 3. **How We Achieved This**
- **Modular Design**: Each feature is a separate module or plugin, making it easy to add or update functionality.
- **Batch Script for Startup**: `start_stark.bat` ensures STARK launches automatically when Windows starts.
- **Voice/Text Command Handling**: Uses speech recognition and text parsing to interpret user commands.
- **File Management**: Python’s built-in libraries handle file operations securely and efficiently.
- **YouTube Integration**: Uses APIs or web scraping to search and play videos.
- **AI Model Integration**: Local models (in `models/`) provide smart responses and automation.
- **GUI**: Built with Python libraries for a native Windows look and feel.
- **Open Source Workflow**: Version control with Git, public repo on GitHub, and clear licensing.

---

## 🤖 LLM Integration (Offline AI)

- **LLM Used:** [Meta-Llama-3.1-8B-Instruct](https://ai.meta.com/llama/) via LM Studio
- **How it works:**
  1. Download and install LM Studio.
  2. Download the Meta-Llama-3.1-8B-Instruct model in LM Studio.
  3. Start a local server in LM Studio (no internet required).
  4. STARK sends queries to the LLM server running locally.
  5. The LLM parses the user’s request and returns a JSON response.
  6. STARK reads the JSON and executes the requested actions (launch apps, manage files, etc.).
- **Privacy:** All AI processing happens offline. The LLM is not connected to any network, ensuring your data stays private.

---

## 💡 Example Queries

Here are some example queries you can use with STARK:

- **"Open Chrome and play a YouTube video about Python tutorials."**
- **"Move all PDF files from Downloads to Documents."**
- **"Search for 'AI news' on YouTube and play the first result."**
- **"Create a new folder called 'Projects' on the Desktop."**
- **"Show me today's system health report."**
- **"Close all running applications."**
- **"Backup my important files to the backup folder."**

STARK will send these queries to the LLM, which parses them and returns a JSON instruction. The main Python program then executes the actions for you!

---

## 🚀 Getting Started
1. **Clone the repository:**
   ```
   git clone https://github.com/Tarunguduri/STARK-desktop-assistant.git
   ```
2. **Install dependencies:**
   ```
   pip install -r requirements.txt
   pip install -r requirements_gui.txt
   ```
3. **Download and set up LM Studio:**
   - Download LM Studio from [lmstudio.ai](https://lmstudio.ai/)
   - Download the Meta-Llama-3.1-8B-Instruct model inside LM Studio
   - Start the local server in LM Studio
4. **Run STARK:**
   ```
   python stark_launcher.py
   ```
5. **(Optional) Add to Startup:**
   - Place `start_stark.bat` in your Windows Startup folder.

---

## 📂 Folder Structure
```
STARK/
├── built_in_plugins.py
├── models/
├── requirements.txt
├── requirements_gui.txt
├── setup.py
├── stark.py
├── stark_gui.py
├── stark_gui_config.py
├── stark_gui_launcher.py
├── stark_gui_notifications.py
├── stark_gui_themes.py
├── stark_launcher.py
├── start_stark.bat
├── LICENSE
├── .gitignore
└── ...
```

---

## 📝 Contributing
Pull requests are welcome! For major changes, please open an issue first to discuss what you would like to change.

---

## 📄 License
This project is licensed under the MIT License.

---

## 🙏 Acknowledgements
Thanks to the open source community and everyone who contributed to Python, speech recognition, desktop automation tools, and LM Studio!

---

## 💬 Contact
For questions or suggestions, open an issue on GitHub or reach out via the repo page.

---

**🗜️ Installation from STARK.zip**

1. **Download the STARK.zip file**  
   Get the zip archive from the release page or your source.

2. **Extract the zip file**  
   - Right-click on `STARK.zip` and select “Extract All…”  
   - Or use the command line:
     ```
     unzip STARK.zip
     ```
     *(On Windows, you can use built-in extraction or a tool like 7-Zip.)*

3. **Navigate to the extracted folder**  
   ```
   cd STARK
   ```

4. **Install dependencies**  
   - For the core assistant:
     ```
     pip install -r requirements.txt
     ```
   - For the GUI (if needed):
     ```
     pip install -r requirements_gui.txt
     ```

5. **Run STARK**  
   ```
   python stark.py
   ```
   *(Or use the provided batch/script launcher if available.)*
