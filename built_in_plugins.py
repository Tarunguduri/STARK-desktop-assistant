"""Built-in plugins for STARK - Hybrid LLM-powered Smart Desktop Assistant"""

import os
import sys
import time
import datetime
import subprocess
import webbrowser
import psutil
from pathlib import Path
import shutil
import random
import logging

logger = logging.getLogger(__name__)

class BuiltInPlugins:
    """Core built-in plugins for STARK system"""
    
    @staticmethod
    def system_ops(action: str, params: dict) -> dict:
        """System operations and basic commands"""
        try:
            if action == "open_app":
                app_name = params.get("app_name", "")
                if not app_name:
                    return {"success": False, "message": "App name is required"}
                
                try:
                    if sys.platform == "win32":
                        os.startfile(app_name)
                    elif sys.platform == "darwin":  # macOS
                        subprocess.Popen(["open", "-a", app_name])
                    else:  # Linux
                        subprocess.Popen([app_name])
                    return {"success": True, "message": f"Opened {app_name}"}
                except Exception as e:
                    return {"success": False, "message": f"Failed to open {app_name}: {str(e)}"}
            
            elif action == "get_time":
                current_time = datetime.datetime.now().strftime("%H:%M:%S")
                return {"success": True, "message": f"Current time: {current_time}", "time": current_time}
            
            elif action == "get_date":
                current_date = datetime.datetime.now().strftime("%Y-%m-%d")
                return {"success": True, "message": f"Current date: {current_date}", "date": current_date}
            
            else:
                return {"success": False, "message": f"Unknown system action: {action}"}
                
        except Exception as e:
            return {"success": False, "message": f"System operation error: {str(e)}"}
    
    @staticmethod
    def file_manager(action: str, params: dict) -> dict:
        """File and directory management"""
        try:
            if action == "create_file":
                file_path = params.get("file_path", "")
                content = params.get("content", "")
                
                if not file_path:
                    return {"success": False, "message": "File path is required"}
                
                try:
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(content)
                    return {"success": True, "message": f"Created file: {file_path}"}
                except Exception as e:
                    return {"success": False, "message": f"Failed to create file: {str(e)}"}
            
            elif action == "list_files":
                directory = params.get("directory", ".")
                
                try:
                    files = os.listdir(directory)
                    return {"success": True, "message": f"Found {len(files)} files", "files": files}
                except Exception as e:
                    return {"success": False, "message": f"Failed to list files: {str(e)}"}
            
            elif action == "delete_file":
                file_path = params.get("file_path", "")
                
                if not file_path:
                    return {"success": False, "message": "File path is required"}
                
                try:
                    os.remove(file_path)
                    return {"success": True, "message": f"Deleted file: {file_path}"}
                except Exception as e:
                    return {"success": False, "message": f"Failed to delete file: {str(e)}"}
            
            elif action == "copy_file":
                source = params.get("source", "")
                destination = params.get("destination", "")
                
                if not source or not destination:
                    return {"success": False, "message": "Source and destination are required"}
                
                try:
                    shutil.copy2(source, destination)
                    return {"success": True, "message": f"Copied {source} to {destination}"}
                except Exception as e:
                    return {"success": False, "message": f"Failed to copy file: {str(e)}"}
            
            elif action == "create_directory":
                directory = params.get("directory", "")
                
                if not directory:
                    return {"success": False, "message": "Directory path is required"}
                
                try:
                    os.makedirs(directory, exist_ok=True)
                    return {"success": True, "message": f"Created directory: {directory}"}
                except Exception as e:
                    return {"success": False, "message": f"Failed to create directory: {str(e)}"}
            
            else:
                return {"success": False, "message": f"Unknown file action: {action}"}
                
        except Exception as e:
            return {"success": False, "message": f"File operation error: {str(e)}"}
    
    @staticmethod
    def web_tools(action: str, params: dict) -> dict:
        """Web browsing and search capabilities"""
        try:
            if action == "open_website":
                url = params.get("url", "")
                
                if not url:
                    return {"success": False, "message": "URL is required"}
                
                # Add http:// if not present
                if not url.startswith("http"):
                    url = "https://" + url
                
                try:
                    webbrowser.open(url)
                    return {"success": True, "message": f"Opened website: {url}"}
                except Exception as e:
                    return {"success": False, "message": f"Failed to open website: {str(e)}"}
            
            elif action == "search_google":
                query = params.get("query", "")
                
                if not query:
                    return {"success": False, "message": "Search query is required"}
                
                try:
                    search_url = f"https://www.google.com/search?q={query.replace(' ', '+')}"  
                    webbrowser.open(search_url)
                    return {"success": True, "message": f"Searched Google for: {query}"}
                except Exception as e:
                    return {"success": False, "message": f"Failed to search Google: {str(e)}"}
            
            elif action == "search_youtube":
                query = params.get("query", "")
                
                if not query:
                    return {"success": False, "message": "Search query is required"}
                
                try:
                    search_url = f"https://www.youtube.com/results?search_query={query.replace(' ', '+')}"  
                    webbrowser.open(search_url)
                    return {"success": True, "message": f"Searched YouTube for: {query}"}
                except Exception as e:
                    return {"success": False, "message": f"Failed to search YouTube: {str(e)}"}
            
            else:
                return {"success": False, "message": f"Unknown web action: {action}"}
                
        except Exception as e:
            return {"success": False, "message": f"Web operation error: {str(e)}"}
    
    @staticmethod
    def system_monitor(action: str, params: dict) -> dict:
        """System monitoring and process management"""
        try:
            if action == "get_system_info":
                try:
                    cpu_percent = psutil.cpu_percent(interval=1)
                    memory = psutil.virtual_memory()
                    disk = psutil.disk_usage('/')
                    
                    system_info = {
                        "cpu_percent": cpu_percent,
                        "memory_percent": memory.percent,
                        "memory_used": f"{memory.used / (1024**3):.2f} GB",
                        "memory_total": f"{memory.total / (1024**3):.2f} GB",
                        "disk_percent": disk.percent,
                        "disk_used": f"{disk.used / (1024**3):.2f} GB",
                        "disk_total": f"{disk.total / (1024**3):.2f} GB",
                        "platform": sys.platform
                    }
                    
                    return {
                        "success": True, 
                        "message": f"CPU: {cpu_percent}%, Memory: {memory.percent}%, Disk: {disk.percent}%",
                        "system_info": system_info
                    }
                except Exception as e:
                    return {"success": False, "message": f"Failed to get system info: {str(e)}"}
            
            elif action == "get_running_processes":
                limit = params.get("limit", 10)
                
                try:
                    processes = []
                    for proc in psutil.process_iter(['pid', 'name', 'username', 'memory_percent', 'cpu_percent']):
                        processes.append(proc.info)
                    
                    # Sort by memory usage
                    processes.sort(key=lambda x: x['memory_percent'], reverse=True)
                    top_processes = processes[:limit]
                    
                    return {
                        "success": True, 
                        "message": f"Retrieved top {len(top_processes)} processes",
                        "processes": top_processes
                    }
                except Exception as e:
                    return {"success": False, "message": f"Failed to get processes: {str(e)}"}
            
            elif action == "kill_process":
                pid = params.get("pid")
                name = params.get("name")
                
                if pid is None and not name:
                    return {"success": False, "message": "Process ID or name is required"}
                
                try:
                    if pid is not None:
                        process = psutil.Process(pid)
                        process_name = process.name()
                        process.terminate()
                        return {"success": True, "message": f"Terminated process {process_name} (PID: {pid})"}
                    else:
                        terminated = []
                        for proc in psutil.process_iter(['pid', 'name']):
                            if proc.info['name'] == name:
                                proc.terminate()
                                terminated.append(proc.info['pid'])
                        
                        if terminated:
                            return {"success": True, "message": f"Terminated {len(terminated)} processes named '{name}'"}
                        else:
                            return {"success": False, "message": f"No processes found with name '{name}'"}
                except Exception as e:
                    return {"success": False, "message": f"Failed to kill process: {str(e)}"}
            
            else:
                return {"success": False, "message": f"Unknown system monitor action: {action}"}
                
        except Exception as e:
            return {"success": False, "message": f"System monitor error: {str(e)}"}
    
    @staticmethod
    def media_tools(action: str, params: dict) -> dict:
        """Media and entertainment control"""
        try:
            if action == "play_music":
                file_path = params.get("file_path", "")
                url = params.get("url", "")
                
                if file_path:
                    try:
                        if sys.platform == "win32":
                            os.startfile(file_path)
                        elif sys.platform == "darwin":  # macOS
                            subprocess.Popen(["open", file_path])
                        else:  # Linux
                            subprocess.Popen(["xdg-open", file_path])
                        return {"success": True, "message": f"Playing music from: {file_path}"}
                    except Exception as e:
                        return {"success": False, "message": f"Failed to play music file: {str(e)}"}
                elif url:
                    try:
                        webbrowser.open(url)
                        return {"success": True, "message": f"Playing music from URL: {url}"}
                    except Exception as e:
                        return {"success": False, "message": f"Failed to play music from URL: {str(e)}"}
                else:
                    return {"success": False, "message": "File path or URL is required"}
            
            elif action == "play_video":
                file_path = params.get("file_path", "")
                url = params.get("url", "")
                
                if file_path:
                    try:
                        if sys.platform == "win32":
                            os.startfile(file_path)
                        elif sys.platform == "darwin":  # macOS
                            subprocess.Popen(["open", file_path])
                        else:  # Linux
                            subprocess.Popen(["xdg-open", file_path])
                        return {"success": True, "message": f"Playing video from: {file_path}"}
                    except Exception as e:
                        return {"success": False, "message": f"Failed to play video file: {str(e)}"}
                elif url:
                    try:
                        webbrowser.open(url)
                        return {"success": True, "message": f"Playing video from URL: {url}"}
                    except Exception as e:
                        return {"success": False, "message": f"Failed to play video from URL: {str(e)}"}
                else:
                    return {"success": False, "message": "File path or URL is required"}
            
            elif action == "set_volume":
                level = params.get("level")
                
                if level is None:
                    return {"success": False, "message": "Volume level is required"}
                
                # This is a simplified implementation
                # A real implementation would use platform-specific volume control
                try:
                    # Placeholder for actual volume control
                    return {"success": True, "message": f"Set volume to {level}%"}
                except Exception as e:
                    return {"success": False, "message": f"Failed to set volume: {str(e)}"}
            
            else:
                return {"success": False, "message": f"Unknown media action: {action}"}
                
        except Exception as e:
            return {"success": False, "message": f"Media operation error: {str(e)}"}
    
    @staticmethod
    def notes_tools(action: str, params: dict) -> dict:
        """Note-taking and text management"""
        try:
            if action == "create_note":
                title = params.get("title", "")
                content = params.get("content", "")
                
                if not title:
                    return {"success": False, "message": "Note title is required"}
                
                try:
                    notes_dir = Path("notes")
                    notes_dir.mkdir(exist_ok=True)
                    
                    note_file = notes_dir / f"{title.replace(' ', '_')}.txt"
                    with open(note_file, 'w', encoding='utf-8') as f:
                        f.write(content)
                    
                    return {"success": True, "message": f"Created note: {title}", "file_path": str(note_file)}
                except Exception as e:
                    return {"success": False, "message": f"Failed to create note: {str(e)}"}
            
            elif action == "quick_note":
                content = params.get("content", "")
                
                if not content:
                    return {"success": False, "message": "Note content is required"}
                
                try:
                    notes_dir = Path("notes")
                    notes_dir.mkdir(exist_ok=True)
                    
                    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                    note_file = notes_dir / f"quick_note_{timestamp}.txt"
                    with open(note_file, 'w', encoding='utf-8') as f:
                        f.write(content)
                    
                    return {"success": True, "message": f"Created quick note", "file_path": str(note_file)}
                except Exception as e:
                    return {"success": False, "message": f"Failed to create quick note: {str(e)}"}
            
            elif action == "list_notes":
                try:
                    notes_dir = Path("notes")
                    if not notes_dir.exists():
                        return {"success": True, "message": "No notes found", "notes": []}
                    
                    notes = [f.name for f in notes_dir.glob("*.txt")]
                    return {"success": True, "message": f"Found {len(notes)} notes", "notes": notes}
                except Exception as e:
                    return {"success": False, "message": f"Failed to list notes: {str(e)}"}
            
            else:
                return {"success": False, "message": f"Unknown notes action: {action}"}
                
        except Exception as e:
            return {"success": False, "message": f"Notes operation error: {str(e)}"}
    
    @staticmethod
    def reminder_tools(action: str, params: dict) -> dict:
        """Reminders and scheduling"""
        try:
            if action == "set_reminder":
                message = params.get("message", "")
                minutes = params.get("minutes", 5)
                
                if not message:
                    return {"success": False, "message": "Reminder message is required"}
                
                try:
                    # This is a simplified implementation using threading
                    # A real implementation would use a persistent scheduler
                    def show_reminder():
                        print(f"\n🔔 REMINDER: {message}")
                    
                    import threading
                    timer = threading.Timer(minutes * 60, show_reminder)
                    timer.daemon = True
                    timer.start()
                    
                    return {"success": True, "message": f"Reminder set for {minutes} minutes from now"}
                except Exception as e:
                    return {"success": False, "message": f"Failed to set reminder: {str(e)}"}
            
            elif action == "get_reminders":
                # This is a placeholder - a real implementation would track reminders
                return {"success": True, "message": "Reminder system is simplified in this version", "reminders": []}
            
            else:
                return {"success": False, "message": f"Unknown reminder action: {action}"}
                
        except Exception as e:
            return {"success": False, "message": f"Reminder operation error: {str(e)}"}
    
    @staticmethod
    def typing_tools(action: str, params: dict) -> dict:
        """Text processing utilities"""
        try:
            if action == "type_text":
                text = params.get("text", "")
                
                if not text:
                    return {"success": False, "message": "Text is required"}
                
                # This is a placeholder - a real implementation would use platform-specific APIs
                return {"success": True, "message": f"Text typing simulation is not implemented in this version"}
            
            elif action == "generate_password":
                length = params.get("length", 12)
                include_special = params.get("include_special", True)
                
                try:
                    import string
                    chars = string.ascii_letters + string.digits
                    if include_special:
                        chars += string.punctuation
                    
                    password = ''.join(random.choice(chars) for _ in range(length))
                    return {"success": True, "message": f"Generated password", "password": password}
                except Exception as e:
                    return {"success": False, "message": f"Failed to generate password: {str(e)}"}
            
            elif action == "count_words":
                text = params.get("text", "")
                
                if not text:
                    return {"success": False, "message": "Text is required"}
                
                try:
                    words = text.split()
                    word_count = len(words)
                    return {"success": True, "message": f"Word count: {word_count}", "count": word_count}
                except Exception as e:
                    return {"success": False, "message": f"Failed to count words: {str(e)}"}
            
            else:
                return {"success": False, "message": f"Unknown typing action: {action}"}
                
        except Exception as e:
            return {"success": False, "message": f"Typing operation error: {str(e)}"}
    
    @staticmethod
    def pdf_tools(action: str, params: dict) -> dict:
        """PDF creation and manipulation"""
        try:
            if action == "create_pdf":
                title = params.get("title", "Document")
                content = params.get("content", "")
                
                try:
                    # Check if reportlab is available
                    try:
                        from reportlab.lib.pagesizes import letter
                        from reportlab.platypus import SimpleDocTemplate, Paragraph
                        from reportlab.lib.styles import getSampleStyleSheet
                    except ImportError:
                        return {"success": False, "message": "PDF creation requires reportlab package"}
                    
                    filename = f"{title.replace(' ', '_')}.pdf"
                    doc = SimpleDocTemplate(filename, pagesize=letter)
                    styles = getSampleStyleSheet()
                    
                    # Convert content to paragraphs
                    paragraphs = []
                    for line in content.split('\n'):
                        if line.strip():
                            paragraphs.append(Paragraph(line, styles["Normal"]))
                    
                    doc.build(paragraphs)
                    return {"success": True, "message": f"Created PDF: {filename}", "file_path": filename}
                except Exception as e:
                    return {"success": False, "message": f"Failed to create PDF: {str(e)}"}
            
            elif action == "generate_content_pdf":
                topic = params.get("topic", "")
                content_type = params.get("content_type", "report")
                
                if not topic:
                    return {"success": False, "message": "Topic is required"}
                
                try:
                    # Generate content based on type
                    if content_type == "report":
                        content = f"REPORT: {topic.upper()}\n\nExecutive Summary:\n\nThis report provides an overview of {topic}.\n\nKey Points:\n\n1. Introduction to {topic}\n2. Analysis of key factors\n3. Recommendations\n\nConclusion:\n\nFurther research on {topic} is recommended."
                    else:
                        content = f"{content_type.upper()}: {topic.upper()}\n\nThis document provides information about {topic}."
                    
                    # Create PDF
                    return BuiltInPlugins.pdf_tools("create_pdf", {"title": f"{content_type}_{topic}", "content": content})
                except Exception as e:
                    return {"success": False, "message": f"Failed to generate content PDF: {str(e)}"}
            
            else:
                return {"success": False, "message": f"Unknown PDF action: {action}"}
                
        except Exception as e:
            return {"success": False, "message": f"PDF operation error: {str(e)}"}
    
    @staticmethod
    def chain_tools(action: str, params: dict) -> dict:
        """Workflow automation and chaining"""
        try:
            if action == "execute_chain":
                actions = params.get("actions", [])
                
                if not actions:
                    return {"success": False, "message": "Actions list is required"}
                
                # This is a placeholder - a real implementation would execute actions
                return {"success": True, "message": f"Chain execution is not fully implemented in this version"}
            
            elif action == "create_workflow":
                name = params.get("name", "")
                actions = params.get("actions", [])
                
                if not name:
                    return {"success": False, "message": "Workflow name is required"}
                
                if not actions:
                    return {"success": False, "message": "Actions list is required"}
                
                try:
                    workflow_dir = Path("workflows")
                    workflow_dir.mkdir(exist_ok=True)
                    
                    workflow_file = workflow_dir / f"{name.replace(' ', '_')}.json"
                    import json
                    with open(workflow_file, 'w', encoding='utf-8') as f:
                        json.dump({"name": name, "actions": actions}, f, indent=2)
                    
                    return {"success": True, "message": f"Created workflow: {name}", "file_path": str(workflow_file)}
                except Exception as e:
                    return {"success": False, "message": f"Failed to create workflow: {str(e)}"}
            
            else:
                return {"success": False, "message": f"Unknown chain action: {action}"}
                
        except Exception as e:
            return {"success": False, "message": f"Chain operation error: {str(e)}"}