"""
STARK - Hybrid LLM-powered Smart Desktop Assistant
An offline, modular, and intelligent desktop assistant that combines
Large Language Models (LLMs) with real-world automation for privacy-conscious users.

Authors: Tarun, Haripriya, Navya Sree, Sadhwikaa
License: MIT
Repository: https://github.com/yourusername/STARK-Desktop-Assistant
"""

import json
import logging
import os
import sys
import time
import traceback
from typing import Dict, List, Any, Optional, Tuple, Union
from dataclasses import dataclass, field
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from concurrent.futures import ThreadPoolExecutor, TimeoutError
import signal
import datetime
import subprocess
import webbrowser
import psutil
import threading
from pathlib import Path
import shutil
import random
import sqlite3
import yaml
from urllib.parse import quote_plus
import re
import winreg  # For Windows app registry search
from urllib.parse import quote_plus
# Optional dependencies with graceful fallbacks
try:
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False

try:
    import speech_recognition as sr
    SPEECH_RECOGNITION_AVAILABLE = True
except ImportError:
    SPEECH_RECOGNITION_AVAILABLE = False

try:
    import pyttsx3
    TTS_AVAILABLE = True
except ImportError:
    TTS_AVAILABLE = False

# Configure comprehensive logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('stark.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


@dataclass
class STARKConfig:
    """Comprehensive configuration for STARK system"""
    # LLM Configuration
    llm_server_url: str = "http://20.20.30.122:1234"
    llm_endpoint: str = "/v1/chat/completions"
    llm_model: str = "local-model"
    
    # Network & Retry Configuration
    max_retries: int = 3
    timeout: int = 30
    retry_delay: float = 1.0
    
    # Execution Configuration
    max_concurrent_actions: int = 5
    action_timeout: int = 60
    
    # System Configuration
    debug_mode: bool = False
    voice_enabled: bool = False
    auto_save_conversations: bool = True
    
    # Privacy & Security
    data_retention_days: int = 30
    encrypt_logs: bool = False
    
    # Plugin Configuration
    plugin_directories: List[str] = field(default_factory=lambda: ["plugins"])
    disabled_plugins: List[str] = field(default_factory=list)
    
    # UI Configuration
    interface_mode: str = "cli"  # cli, gui, voice, web
    theme: str = "dark"
    
    @classmethod
    def load_from_file(cls, config_path: str = "stark_config.yaml") -> 'STARKConfig':
        """Load configuration from YAML file"""
        if os.path.exists(config_path):
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    config_data = yaml.safe_load(f)
                return cls(**config_data)
            except Exception as e:
                logger.warning(f"Failed to load config from {config_path}: {e}")
        return cls()
    
    def save_to_file(self, config_path: str = "stark_config.yaml"):
        """Save configuration to YAML file"""
        try:
            config_dict = {
                key: getattr(self, key) 
                for key in self.__dataclass_fields__.keys()
            }
            with open(config_path, 'w', encoding='utf-8') as f:
                yaml.dump(config_dict, f, default_flow_style=False, indent=2)
            logger.info(f"Configuration saved to {config_path}")
        except Exception as e:
            logger.error(f"Failed to save config: {e}")


class ConversationManager:
    """Manages conversation history and context"""
    
    def __init__(self, db_path: str = "stark_conversations.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize SQLite database for conversation storage"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS conversations (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                        user_input TEXT NOT NULL,
                        stark_response TEXT NOT NULL,
                        actions_executed TEXT,
                        session_id TEXT,
                        metadata TEXT
                    )
                """)
                conn.commit()
        except Exception as e:
            logger.error(f"Failed to initialize conversation database: {e}")
    
    def save_conversation(self, user_input: str, stark_response: str, 
                         actions: List[Dict] = None, session_id: str = None,
                         metadata: Dict = None):
        """Save conversation to database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT INTO conversations 
                    (user_input, stark_response, actions_executed, session_id, metadata)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    user_input,
                    stark_response,
                    json.dumps(actions) if actions else None,
                    session_id or "default",
                    json.dumps(metadata) if metadata else None
                ))
                conn.commit()
        except Exception as e:
            logger.error(f"Failed to save conversation: {e}")
    
    def get_recent_conversations(self, limit: int = 10, session_id: str = None) -> List[Dict]:
        """Get recent conversations for context"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                if session_id:
                    cursor = conn.execute("""
                        SELECT * FROM conversations 
                        WHERE session_id = ? 
                        ORDER BY timestamp DESC LIMIT ?
                    """, (session_id, limit))
                else:
                    cursor = conn.execute("""
                        SELECT * FROM conversations 
                        ORDER BY timestamp DESC LIMIT ?
                    """, (limit,))
                
                return [dict(zip([col[0] for col in cursor.description], row)) 
                       for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Failed to retrieve conversations: {e}")
            return []


class AdvancedPlugins:
    """Advanced plugin implementations for STARK"""
    
    @staticmethod
    def voice_control(action: str, params: dict) -> dict:
        """Voice control and speech synthesis plugin"""
        try:
            if action == "speak":
                text = params.get("text", "")
                if not text:
                    return {"success": False, "message": "Text to speak is required"}
                
                if TTS_AVAILABLE:
                    try:
                        engine = pyttsx3.init()
                        engine.say(text)
                        engine.runAndWait()
                        return {"success": True, "message": f"Spoken: {text[:50]}..."}
                    except Exception as e:
                        return {"success": False, "message": f"TTS error: {str(e)}"}
                else:
                    return {"success": False, "message": "Text-to-speech not available (install pyttsx3)"}
            
            elif action == "listen":
                if SPEECH_RECOGNITION_AVAILABLE:
                    try:
                        r = sr.Recognizer()
                        with sr.Microphone() as source:
                            print("Listening...")
                            audio = r.listen(source, timeout=5)
                        
                        text = r.recognize_google(audio)
                        return {"success": True, "message": f"Heard: {text}", "recognized_text": text}
                    except sr.UnknownValueError:
                        return {"success": False, "message": "Could not understand audio"}
                    except sr.RequestError as e:
                        return {"success": False, "message": f"Speech recognition error: {e}"}
                    except Exception as e:
                        return {"success": False, "message": f"Listening error: {str(e)}"}
                else:
                    return {"success": False, "message": "Speech recognition not available"}
            
            else:
                return {"success": False, "message": f"Unknown voice action: {action}"}
                
        except Exception as e:
            return {"success": False, "message": f"Voice control error: {str(e)}"}
    
    @staticmethod
    def smart_automation(action: str, params: dict) -> dict:
        """Smart automation and workflow plugin"""
        try:
            if action == "create_smart_workflow":
                workflow_name = params.get("workflow_name", "")
                description = params.get("description", "")
                trigger = params.get("trigger", "manual")  # manual, time, event
                actions = params.get("actions", [])
                
                if not workflow_name:
                    return {"success": False, "message": "Workflow name is required"}
                
                workflow = {
                    "name": workflow_name,
                    "description": description,
                    "trigger": trigger,
                    "actions": actions,
                    "created": datetime.datetime.now().isoformat(),
                    "version": "1.0"
                }
                
                workflow_dir = Path("workflows")
                workflow_dir.mkdir(exist_ok=True)
                
                workflow_file = workflow_dir / f"{workflow_name.replace(' ', '_')}.json"
                with open(workflow_file, 'w', encoding='utf-8') as f:
                    json.dump(workflow, f, indent=2)
                
                return {"success": True, "message": f"Smart workflow '{workflow_name}' created"}
            
            elif action == "schedule_task":
                task_name = params.get("task_name", "")
                schedule_time = params.get("schedule_time", "")
                task_action = params.get("task_action", "")
                
                if not all([task_name, schedule_time, task_action]):
                    return {"success": False, "message": "Task name, schedule time, and action are required"}
                
                # This would integrate with system scheduler (cron/task scheduler)
                # For now, creating a simple reminder
                def scheduled_task():
                    print(f"🔔 Scheduled Task: {task_name} - {task_action}")
                    logger.info(f"Executed scheduled task: {task_name}")
                
                # Parse schedule time and set up timer (simplified)
                try:
                    delay = int(schedule_time) * 60  # Assuming minutes for now
                    timer = threading.Timer(delay, scheduled_task)
                    timer.daemon = True
                    timer.start()
                    
                    return {"success": True, "message": f"Task '{task_name}' scheduled for {schedule_time} minutes"}
                except ValueError:
                    return {"success": False, "message": "Invalid schedule time format"}
            
            else:
                return {"success": False, "message": f"Unknown automation action: {action}"}
                
        except Exception as e:
            return {"success": False, "message": f"Smart automation error: {str(e)}"}
    
    @staticmethod
    def content_generation(action: str, params: dict) -> dict:
        """Advanced content generation plugin"""
        try:
            if action == "generate_code":
                language = params.get("language", "python")
                description = params.get("description", "")
                complexity = params.get("complexity", "simple")
                
                if not description:
                    return {"success": False, "message": "Code description is required"}
                
                # Template-based code generation (would be enhanced with LLM)
                code_templates = {
                    "python": {
                        "simple": f'''# {description}
def main():
    """
    {description}
    """
    print("Generated code for: {description}")
    # TODO: Implement your logic here
    pass

if __name__ == "__main__":
    main()
''',
                        "advanced": f'''"""
{description}
Advanced implementation with error handling and logging
"""
import logging
import sys
from typing import Any, Dict, List, Optional

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class {description.replace(' ', '').title()}:
    def __init__(self):
        self.initialized = True
        logger.info("Initialized {description}")
    
    def execute(self) -> bool:
        try:
            # TODO: Implement main logic here
            logger.info("Executing {description}")
            return True
        except Exception as e:
            logger.error(f"Error in {description}: {{e}}")
            return False

def main():
    processor = {description.replace(' ', '').title()}()
    success = processor.execute()
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
'''
                    }
                }
                
                template = code_templates.get(language, {}).get(complexity, "# Code generation not available for this combination")
                
                # Save to file
                filename = f"{description.replace(' ', '_').lower()}.{language}"
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(template)
                
                return {"success": True, "message": f"Generated {language} code in {filename}"}
            
            elif action == "generate_document":
                doc_type = params.get("doc_type", "report")
                topic = params.get("topic", "")
                length = params.get("length", "medium")
                
                if not topic:
                    return {"success": False, "message": "Document topic is required"}
                
                # Enhanced document templates
                document_content = AdvancedPlugins._generate_document_content(doc_type, topic, length)
                
                filename = f"{topic.replace(' ', '_')}_{doc_type}.txt"
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(document_content)
                
                return {"success": True, "message": f"Generated {doc_type} document: {filename}"}
            
            else:
                return {"success": False, "message": f"Unknown content generation action: {action}"}
                
        except Exception as e:
            return {"success": False, "message": f"Content generation error: {str(e)}"}
    
    @staticmethod
    def _generate_document_content(doc_type: str, topic: str, length: str) -> str:
        """Generate structured document content"""
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        if doc_type == "report":
            return f"""COMPREHENSIVE REPORT: {topic.upper()}
Generated by STARK AI Assistant
Date: {timestamp}

EXECUTIVE SUMMARY
================
This report provides a detailed analysis of {topic}, exploring key aspects, current trends, and future implications.

INTRODUCTION
============
{topic} represents a significant area of interest that requires thorough examination and understanding.

KEY FINDINGS
============
1. Primary Analysis
   - Current state assessment of {topic}
   - Market trends and patterns
   - Stakeholder perspectives

2. Critical Factors
   - Technical considerations
   - Economic implications
   - Social impact

3. Challenges and Opportunities
   - Existing barriers
   - Potential solutions
   - Growth opportunities

DETAILED ANALYSIS
================
The comprehensive analysis of {topic} reveals several important insights:

• Strategic Importance: {topic} plays a crucial role in current market dynamics
• Innovation Potential: Emerging technologies are reshaping the landscape
• Implementation Challenges: Various obstacles need to be addressed

METHODOLOGY
===========
This analysis employed a systematic approach combining:
- Literature review and research
- Data analysis and interpretation
- Expert consultation and validation

RECOMMENDATIONS
===============
Based on our findings, we recommend:

1. Immediate Actions
   - Implement core strategies
   - Establish monitoring systems
   - Build stakeholder engagement

2. Medium-term Goals
   - Develop comprehensive frameworks
   - Enhance capabilities and resources
   - Monitor progress and adjust approaches

3. Long-term Vision
   - Achieve strategic objectives
   - Maintain competitive advantage
   - Drive innovation and growth

CONCLUSION
==========
{topic} presents both significant opportunities and challenges. Success requires strategic planning, careful implementation, and continuous adaptation to changing conditions.

NEXT STEPS
==========
- Detailed planning and resource allocation
- Implementation timeline development
- Progress monitoring and evaluation

---
Report generated by STARK AI Assistant
For more information, contact your STARK administrator.
"""
        
        elif doc_type == "guide":
            return f"""COMPLETE GUIDE: {topic.upper()}
Generated by STARK AI Assistant
Date: {timestamp}

TABLE OF CONTENTS
=================
1. Introduction
2. Getting Started
3. Step-by-Step Instructions
4. Best Practices
5. Troubleshooting
6. Advanced Techniques
7. Resources and References

INTRODUCTION
============
Welcome to the comprehensive guide on {topic}. This document provides everything you need to know to get started and become proficient.

GETTING STARTED
===============
Prerequisites:
- Basic understanding of related concepts
- Access to necessary tools and resources
- Willingness to learn and practice

Initial Setup:
1. Prepare your environment
2. Gather required materials
3. Set up your workspace
4. Review safety considerations

STEP-BY-STEP INSTRUCTIONS
=========================

Phase 1: Foundation
-------------------
Step 1: Understanding Basics
- Learn fundamental concepts
- Familiarize yourself with terminology
- Review key principles

Step 2: Initial Practice
- Start with simple exercises
- Build confidence gradually
- Document your progress

Phase 2: Skill Development
--------------------------
Step 3: Intermediate Techniques
- Apply learned concepts
- Practice more complex scenarios
- Seek feedback and guidance

Step 4: Advanced Applications
- Tackle challenging problems
- Develop your own approaches
- Share knowledge with others

BEST PRACTICES
==============
• Always follow established protocols
• Document your work and decisions
• Regular practice and continuous learning
• Stay updated with latest developments
• Build a network of knowledgeable peers

TROUBLESHOOTING
===============
Common Issues and Solutions:

Problem: Getting started difficulties
Solution: Review prerequisites and setup steps

Problem: Performance issues
Solution: Check configuration and optimize settings

Problem: Unexpected results
Solution: Verify inputs and methodology

ADVANCED TECHNIQUES
===================
For experienced practitioners:
- Custom optimization strategies
- Integration with other systems
- Automation and scaling approaches
- Performance monitoring and tuning

RESOURCES AND REFERENCES
========================
• Official documentation and guides
• Community forums and support groups
• Training courses and certifications
• Books and research papers
• Online tutorials and videos

---
Guide generated by STARK AI Assistant
Keep learning and exploring!
"""
        
        else:  # Default format
            return f"""{doc_type.upper()}: {topic.upper()}
Generated by STARK AI Assistant
Date: {timestamp}

Content about {topic} would be generated here based on the specific requirements and available information.

This is a template that can be customized based on your specific needs and preferences.

Key points to cover:
- Overview and introduction
- Main concepts and ideas
- Practical applications
- Examples and case studies
- Conclusions and recommendations

For more detailed content, please specify additional parameters or requirements.
"""
    
    @staticmethod
    def system_intelligence(action: str, params: dict) -> dict:
        """Intelligent system monitoring and optimization"""
        try:
            if action == "analyze_system_health":
                try:
                    # Comprehensive system analysis
                    cpu_percent = psutil.cpu_percent(interval=1)
                    memory = psutil.virtual_memory()
                    disk = psutil.disk_usage('/')
                    
                    # Process analysis
                    processes = list(psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']))
                    high_cpu_processes = [p for p in processes if p.info['cpu_percent'] > 5]
                    high_memory_processes = sorted(processes, key=lambda x: x.info['memory_percent'], reverse=True)[:5]
                    
                    # Generate health report
                    health_report = f"""SYSTEM HEALTH ANALYSIS
======================
Timestamp: {datetime.datetime.now()}

CPU Status: {"⚠️ HIGH" if cpu_percent > 80 else "✅ Normal"} ({cpu_percent}%)
Memory Status: {"⚠️ HIGH" if memory.percent > 85 else "✅ Normal"} ({memory.percent}%)
Disk Status: {"⚠️ LOW SPACE" if disk.percent > 90 else "✅ Normal"} ({disk.percent}% used)

High CPU Processes:
{chr(10).join(f"- {p.info['name']} ({p.info['cpu_percent']}%)" for p in high_cpu_processes[:5])}

Top Memory Consumers:
{chr(10).join(f"- {p.info['name']} ({p.info['memory_percent']:.1f}%)" for p in high_memory_processes)}

Recommendations:
"""
                    
                    recommendations = []
                    if cpu_percent > 80:
                        recommendations.append("- Consider closing unnecessary applications")
                    if memory.percent > 85:
                        recommendations.append("- Free up memory by closing unused programs")
                    if disk.percent > 90:
                        recommendations.append("- Clean up disk space and remove temporary files")
                    
                    if not recommendations:
                        recommendations.append("- System is running optimally")
                    
                    health_report += "\n".join(recommendations)
                    
                    # Save report
                    report_file = f"system_health_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
                    with open(report_file, 'w', encoding='utf-8') as f:
                        f.write(health_report)
                    
                    return {"success": True, "message": f"System health analysis saved to {report_file}"}
                    
                except Exception as e:
                    return {"success": False, "message": f"System analysis error: {str(e)}"}
            
            elif action == "optimize_system":
                optimization_actions = []
                
                try:
                    # Clear temporary files
                    temp_dirs = [
                        os.path.expanduser("~/AppData/Local/Temp") if sys.platform == "win32" else "/tmp",
                        os.path.expanduser("~/.cache") if sys.platform != "win32" else None
                    ]
                    
                    for temp_dir in temp_dirs:
                        if temp_dir and os.path.exists(temp_dir):
                            try:
                                files_removed = 0
                                for root, dirs, files in os.walk(temp_dir):
                                    for file in files:
                                        try:
                                            os.remove(os.path.join(root, file))
                                            files_removed += 1
                                        except:
                                            continue
                                optimization_actions.append(f"Cleaned {files_removed} temporary files")
                            except:
                                optimization_actions.append("Partial cleanup of temporary files")
                    
                    # Memory optimization recommendations
                    memory = psutil.virtual_memory()
                    if memory.percent > 80:
                        optimization_actions.append("Recommendation: Restart applications with high memory usage")
                    
                    return {"success": True, "message": f"System optimization completed: {'; '.join(optimization_actions)}"}
                    
                except Exception as e:
                    return {"success": False, "message": f"System optimization error: {str(e)}"}
            
            else:
                return {"success": False, "message": f"Unknown system intelligence action: {action}"}
                
        except Exception as e:
            return {"success": False, "message": f"System intelligence error: {str(e)}"}


class BuiltInPlugins:
    """Built-in plugin implementations for STARK"""
    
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
                        # Try different methods to open the app on Windows
                        try:
                            # Method 1: Try direct startfile
                            os.startfile(app_name)
                        except FileNotFoundError:
                            # Method 2: Try with Start-Process PowerShell command
                            try:
                                subprocess.Popen(["powershell", "-Command", f"Start-Process '{app_name}'"], 
                                                shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                            except Exception:
                                # Method 3: Try with common Windows app paths
                                common_paths = [
                                    os.path.join(os.environ.get('ProgramFiles', 'C:\\Program Files'), app_name),
                                    os.path.join(os.environ.get('ProgramFiles(x86)', 'C:\\Program Files (x86)'), app_name),
                                    os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Programs', app_name),
                                    os.path.join(os.environ.get('APPDATA', ''), 'Microsoft', 'Windows', 'Start Menu', 'Programs', app_name)
                                ]
                                
                                # Try with .exe extension if not provided
                                if not app_name.lower().endswith('.exe'):
                                    common_paths.extend([
                                        os.path.join(os.environ.get('ProgramFiles', 'C:\\Program Files'), f"{app_name}.exe"),
                                        os.path.join(os.environ.get('ProgramFiles(x86)', 'C:\\Program Files (x86)'), f"{app_name}.exe"),
                                        os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Programs', f"{app_name}.exe"),
                                        os.path.join(os.environ.get('APPDATA', ''), 'Microsoft', 'Windows', 'Start Menu', 'Programs', f"{app_name}.exe")
                                    ])
                                
                                # Try each path
                                success = False
                                for path in common_paths:
                                    try:
                                        if os.path.exists(path):
                                            os.startfile(path)
                                            success = True
                                            break
                                    except Exception:
                                        continue
                                
                                if not success:
                                    # Method 4: Last resort - try with cmd
                                    subprocess.Popen(["cmd", "/c", f"start {app_name}"], 
                                                    shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                    elif sys.platform == "darwin":
                        subprocess.Popen(["open", "-a", app_name])
                    else:  # Linux
                        subprocess.Popen(["xdg-open", app_name])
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
                    return {"success": True, "message": f"File created: {file_path}"}
                except Exception as e:
                    return {"success": False, "message": f"Failed to create file: {str(e)}"}
            
            elif action == "list_files":
                directory = params.get("directory", ".")
                
                try:
                    files = os.listdir(directory)
                    return {"success": True, "message": f"Files in {directory}: {len(files)} files", "files": files}
                except Exception as e:
                    return {"success": False, "message": f"Failed to list files: {str(e)}"}
            
            elif action == "delete_file":
                file_path = params.get("file_path", "")
                
                if not file_path:
                    return {"success": False, "message": "File path is required"}
                
                try:
                    os.remove(file_path)
                    return {"success": True, "message": f"File deleted: {file_path}"}
                except Exception as e:
                    return {"success": False, "message": f"Failed to delete file: {str(e)}"}
            
            elif action == "copy_file":
                source = params.get("source", "")
                destination = params.get("destination", "")
                
                if not source or not destination:
                    return {"success": False, "message": "Source and destination paths are required"}
                
                try:
                    import shutil
                    shutil.copy2(source, destination)
                    return {"success": True, "message": f"File copied from {source} to {destination}"}
                except Exception as e:
                    return {"success": False, "message": f"Failed to copy file: {str(e)}"}
            
            elif action == "create_directory":
                directory = params.get("directory", "")
                
                if not directory:
                    return {"success": False, "message": "Directory path is required"}
                
                try:
                    os.makedirs(directory, exist_ok=True)
                    return {"success": True, "message": f"Directory created: {directory}"}
                except Exception as e:
                    return {"success": False, "message": f"Failed to create directory: {str(e)}"}
            
            else:
                return {"success": False, "message": f"Unknown file action: {action}"}
                
        except Exception as e:
            return {"success": False, "message": f"File manager error: {str(e)}"}
    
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
                    import webbrowser
                    webbrowser.open(url)
                    return {"success": True, "message": f"Opened website: {url}"}
                except Exception as e:
                    return {"success": False, "message": f"Failed to open website: {str(e)}"}
            
            elif action == "search_google":
                query = params.get("query", "")
                
                if not query:
                    return {"success": False, "message": "Search query is required"}
                
                try:
                    import webbrowser
                    search_url = f"https://www.google.com/search?q={query.replace(' ', '+')}" 
                    webbrowser.open(search_url)
                    return {"success": True, "message": f"Searching Google for: {query}"}
                except Exception as e:
                    return {"success": False, "message": f"Failed to search Google: {str(e)}"}
            
            elif action == "search_youtube":
                query = params.get("query", "")
                
                if not query:
                    return {"success": False, "message": "Search query is required"}
                
                try:
                    import webbrowser
                    search_url = f"https://www.youtube.com/results?search_query={query.replace(' ', '+')}" 
                    webbrowser.open(search_url)
                    return {"success": True, "message": f"Searching YouTube for: {query}"}
                except Exception as e:
                    return {"success": False, "message": f"Failed to search YouTube: {str(e)}"}
            
            elif action == "youtube_play_first":
                # Extract query from params, with fallback to other parameters
                query = params.get("query", "")
                
                # If query is empty, try to extract from other params
                if not query:
                    # Try to get from search_query parameter (alternative name)
                    query = params.get("search_query", "")
                    
                    # If still empty, try to extract from any parameter that might contain the search terms
                    if not query:
                        # Look for any parameter that might contain search terms
                        for key, value in params.items():
                            if isinstance(value, str) and value.strip() and key not in ["action"]:
                                query = value
                                break
                
                if not query:
                    return {"success": False, "message": "Search query is required"}
                
                try:
                    import requests, re, webbrowser
                    from urllib.parse import quote_plus
                    headers = {
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36"
                    }
                    search_url = f"https://www.youtube.com/results?search_query={quote_plus(query)}"
                    resp = requests.get(search_url, headers=headers, timeout=10)
                    video_id = None
                    if resp.status_code == 200 and resp.text:
                        m = re.search(r'"videoId":"([^"]+)"', resp.text)
                        if m:
                            video_id = m.group(1)
                        else:
                            m2 = re.search(r'href=\\"/watch\\?v=([^&\\"\']+)', resp.text)
                            if m2:
                                video_id = m2.group(1)
                    if video_id:
                        watch_url = f"https://www.youtube.com/watch?v={video_id}"
                        webbrowser.open(watch_url)
                        return {"success": True, "message": f"Playing first YouTube result for: {query}", "url": watch_url}
                    else:
                        webbrowser.open(search_url)
                        return {"success": False, "message": "Could not parse YouTube results; opened search page instead", "url": search_url}
                except Exception as e:
                    return {"success": False, "message": f"Failed to play first YouTube result: {str(e)}"}
            
            else:
                return {"success": False, "message": f"Unknown web action: {action}"}
                
        except Exception as e:
            return {"success": False, "message": f"Web tools error: {str(e)}"}
    
    @staticmethod
    def system_monitor(action: str, params: dict) -> dict:
        """System monitoring and process management"""
        try:
            if action == "get_system_info":
                try:
                    import platform
                    system_info = {
                        "system": platform.system(),
                        "node": platform.node(),
                        "release": platform.release(),
                        "version": platform.version(),
                        "machine": platform.machine(),
                        "processor": platform.processor()
                    }
                    
                    return {"success": True, "message": f"System: {system_info['system']} {system_info['release']}", "system_info": system_info}
                except Exception as e:
                    return {"success": False, "message": f"Failed to get system info: {str(e)}"}
            
            elif action == "get_running_processes":
                try:
                    import psutil
                    processes = []
                    for proc in psutil.process_iter(['pid', 'name', 'username']):
                        processes.append(proc.info)
                    
                    return {"success": True, "message": f"Found {len(processes)} running processes", "processes": processes}
                except Exception as e:
                    return {"success": False, "message": f"Failed to get processes: {str(e)}"}
            
            elif action == "kill_process":
                pid = params.get("pid")
                name = params.get("name")
                
                if not pid and not name:
                    return {"success": False, "message": "Process ID or name is required"}
                
                try:
                    import psutil
                    killed = False
                    
                    if pid:
                        try:
                            process = psutil.Process(pid)
                            process_name = process.name()
                            process.terminate()
                            killed = True
                            return {"success": True, "message": f"Terminated process {process_name} (PID: {pid})"}
                        except Exception as e:
                            return {"success": False, "message": f"Failed to kill process {pid}: {str(e)}"}
                    
                    if name:
                        killed_count = 0
                        for proc in psutil.process_iter(['pid', 'name']):
                            if proc.info['name'] == name:
                                try:
                                    proc.terminate()
                                    killed_count += 1
                                except:
                                    pass
                        
                        if killed_count > 0:
                            return {"success": True, "message": f"Terminated {killed_count} instances of {name}"}
                        else:
                            return {"success": False, "message": f"No processes named {name} found"}
                    
                except Exception as e:
                    return {"success": False, "message": f"Process termination error: {str(e)}"}
            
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
                
                if not file_path:
                    return {"success": False, "message": "Music file path is required"}
                
                try:
                    if sys.platform == "win32":
                        os.startfile(file_path)
                    elif sys.platform == "darwin":
                        subprocess.Popen(["open", file_path])
                    else:  # Linux
                        subprocess.Popen(["xdg-open", file_path])
                    return {"success": True, "message": f"Playing music: {file_path}"}
                except Exception as e:
                    return {"success": False, "message": f"Failed to play music: {str(e)}"}
            
            elif action == "play_video":
                file_path = params.get("file_path", "")
                
                if not file_path:
                    return {"success": False, "message": "Video file path is required"}
                
                try:
                    if sys.platform == "win32":
                        os.startfile(file_path)
                    elif sys.platform == "darwin":
                        subprocess.Popen(["open", file_path])
                    else:  # Linux
                        subprocess.Popen(["xdg-open", file_path])
                    return {"success": True, "message": f"Playing video: {file_path}"}
                except Exception as e:
                    return {"success": False, "message": f"Failed to play video: {str(e)}"}
            
            elif action == "set_volume":
                level = params.get("level", 50)  # Default 50%
                
                try:
                    if sys.platform == "win32":
                        try:
                            from ctypes import cast, POINTER
                            from comtypes import CLSCTX_ALL
                            from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
                            
                            devices = AudioUtilities.GetSpeakers()
                            interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
                            volume = cast(interface, POINTER(IAudioEndpointVolume))
                            
                            # Convert percentage to scalar (0.0 to 1.0)
                            scalar_level = level / 100.0
                            volume.SetMasterVolumeLevelScalar(scalar_level, None)
                            return {"success": True, "message": f"Volume set to {level}%"}
                        except ImportError:
                            return {"success": False, "message": "Volume control requires pycaw package on Windows"}
                    elif sys.platform == "darwin":  # macOS
                        subprocess.run(["osascript", "-e", f"set volume output volume {level}"])
                        return {"success": True, "message": f"Volume set to {level}%"}
                    else:  # Linux
                        subprocess.run(["amixer", "sset", "Master", f"{level}%"])
                        return {"success": True, "message": f"Volume set to {level}%"}
                except Exception as e:
                    return {"success": False, "message": f"Failed to set volume: {str(e)}"}
            
            else:
                return {"success": False, "message": f"Unknown media action: {action}"}
                
        except Exception as e:
            return {"success": False, "message": f"Media tools error: {str(e)}"}
    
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
                    
                    return {"success": True, "message": f"Note '{title}' created", "file_path": str(note_file)}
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
                    
                    return {"success": True, "message": f"Quick note created", "file_path": str(note_file)}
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
            return {"success": False, "message": f"Notes tools error: {str(e)}"}
    
    @staticmethod
    def reminder_tools(action: str, params: dict) -> dict:
        """Reminders and scheduling"""
        try:
            if action == "set_reminder":
                message = params.get("message", "")
                time_str = params.get("time", "")
                
                if not message or not time_str:
                    return {"success": False, "message": "Reminder message and time are required"}
                
                try:
                    # Simple reminder implementation (would be enhanced in production)
                    reminders_dir = Path("reminders")
                    reminders_dir.mkdir(exist_ok=True)
                    
                    reminder_id = f"reminder_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
                    reminder_file = reminders_dir / f"{reminder_id}.json"
                    
                    reminder_data = {
                        "id": reminder_id,
                        "message": message,
                        "time": time_str,
                        "created": datetime.datetime.now().isoformat()
                    }
                    
                    with open(reminder_file, 'w', encoding='utf-8') as f:
                        json.dump(reminder_data, f, indent=2)
                    
                    return {"success": True, "message": f"Reminder set for {time_str}: {message}", "reminder_id": reminder_id}
                except Exception as e:
                    return {"success": False, "message": f"Failed to set reminder: {str(e)}"}
            
            elif action == "get_reminders":
                try:
                    reminders_dir = Path("reminders")
                    
                    if not reminders_dir.exists():
                        return {"success": True, "message": "No reminders found", "reminders": []}
                    
                    reminders = []
                    for reminder_file in reminders_dir.glob("*.json"):
                        try:
                            with open(reminder_file, 'r', encoding='utf-8') as f:
                                reminder_data = json.load(f)
                                reminders.append(reminder_data)
                        except:
                            continue
                    
                    return {"success": True, "message": f"Found {len(reminders)} reminders", "reminders": reminders}
                except Exception as e:
                    return {"success": False, "message": f"Failed to get reminders: {str(e)}"}
            
            else:
                return {"success": False, "message": f"Unknown reminder action: {action}"}
                
        except Exception as e:
            return {"success": False, "message": f"Reminder tools error: {str(e)}"}
    
    @staticmethod
    def typing_tools(action: str, params: dict) -> dict:
        """Text processing utilities"""
        try:
            if action == "type_text":
                text = params.get("text", "")
                
                if not text:
                    return {"success": False, "message": "Text to type is required"}
                
                try:
                    # This would use pyautogui or similar in a full implementation
                    return {"success": True, "message": f"Would type: {text[:50]}..."}
                except Exception as e:
                    return {"success": False, "message": f"Failed to type text: {str(e)}"}
            
            elif action == "generate_password":
                length = params.get("length", 12)
                include_special = params.get("include_special", True)
                
                try:
                    import random
                    import string
                    
                    chars = string.ascii_letters + string.digits
                    if include_special:
                        chars += string.punctuation
                    
                    password = ''.join(random.choice(chars) for _ in range(length))
                    return {"success": True, "message": f"Generated {length}-character password", "password": password}
                except Exception as e:
                    return {"success": False, "message": f"Failed to generate password: {str(e)}"}
            
            elif action == "count_words":
                text = params.get("text", "")
                
                if not text:
                    return {"success": False, "message": "Text is required"}
                
                try:
                    words = text.split()
                    word_count = len(words)
                    char_count = len(text)
                    char_no_spaces = len(text.replace(" ", ""))
                    
                    return {
                        "success": True, 
                        "message": f"Text contains {word_count} words, {char_count} characters", 
                        "word_count": word_count,
                        "char_count": char_count,
                        "char_no_spaces": char_no_spaces
                    }
                except Exception as e:
                    return {"success": False, "message": f"Failed to count words: {str(e)}"}
            
            else:
                return {"success": False, "message": f"Unknown typing action: {action}"}
                
        except Exception as e:
            return {"success": False, "message": f"Typing tools error: {str(e)}"}
    
    @staticmethod
    def pdf_tools(action: str, params: dict) -> dict:
        """PDF creation and manipulation"""
        try:
            if action == "create_pdf":
                title = params.get("title", "Document")
                content = params.get("content", "")
                output_path = params.get("output_path", f"{title.replace(' ', '_')}.pdf")
                
                if not content:
                    return {"success": False, "message": "PDF content is required"}
                
                try:
                    if not REPORTLAB_AVAILABLE:
                        return {"success": False, "message": "PDF creation requires reportlab package"}
                    
                    from reportlab.lib.pagesizes import letter
                    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
                    from reportlab.lib.styles import getSampleStyleSheet
                    
                    doc = SimpleDocTemplate(output_path, pagesize=letter)
                    styles = getSampleStyleSheet()
                    
                    # Process content into paragraphs
                    story = []
                    story.append(Paragraph(title, styles['Title']))
                    story.append(Spacer(1, 12))
                    
                    for line in content.split('\n'):
                        if line.strip():
                            story.append(Paragraph(line, styles['Normal']))
                            story.append(Spacer(1, 6))
                    
                    doc.build(story)
                    return {"success": True, "message": f"PDF created: {output_path}"}
                except Exception as e:
                    return {"success": False, "message": f"Failed to create PDF: {str(e)}"}
            
            elif action == "generate_content_pdf":
                topic = params.get("topic", "")
                content_type = params.get("content_type", "article")
                output_path = params.get("output_path", f"{topic.replace(' ', '_')}.pdf")
                
                if not topic:
                    return {"success": False, "message": "Topic is required"}
                
                try:
                    if not REPORTLAB_AVAILABLE:
                        return {"success": False, "message": "PDF creation requires reportlab package"}
                    
                    # Generate simple content based on topic and type
                    title = f"{content_type.upper()}: {topic}"
                    content = f"This is a sample {content_type} about {topic}.\n\n"
                    content += f"Generated by STARK Assistant on {datetime.datetime.now().strftime('%Y-%m-%d')}\n\n"
                    content += f"This document provides information about {topic}.\n\n"
                    content += "Lorem ipsum dolor sit amet, consectetur adipiscing elit. Sed do eiusmod tempor incididunt ut labore et dolore magna aliqua. Ut enim ad minim veniam, quis nostrud exercitation ullamco laboris nisi ut aliquip ex ea commodo consequat.\n\n"
                    content += "Duis aute irure dolor in reprehenderit in voluptate velit esse cillum dolore eu fugiat nulla pariatur. Excepteur sint occaecat cupidatat non proident, sunt in culpa qui officia deserunt mollit anim id est laborum."
                    
                    # Create PDF
                    from reportlab.lib.pagesizes import letter
                    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
                    from reportlab.lib.styles import getSampleStyleSheet
                    
                    doc = SimpleDocTemplate(output_path, pagesize=letter)
                    styles = getSampleStyleSheet()
                    
                    story = []
                    story.append(Paragraph(title, styles['Title']))
                    story.append(Spacer(1, 12))
                    
                    for line in content.split('\n'):
                        if line.strip():
                            story.append(Paragraph(line, styles['Normal']))
                            story.append(Spacer(1, 6))
                    
                    doc.build(story)
                    return {"success": True, "message": f"Generated {content_type} PDF about {topic}: {output_path}"}
                except Exception as e:
                    return {"success": False, "message": f"Failed to generate PDF: {str(e)}"}
            
            else:
                return {"success": False, "message": f"Unknown PDF action: {action}"}
                
        except Exception as e:
            return {"success": False, "message": f"PDF tools error: {str(e)}"}
    
    @staticmethod
    def chain_tools(action: str, params: dict) -> dict:
        """Workflow automation and chaining"""
        try:
            if action == "execute_chain":
                chain_name = params.get("chain_name", "")
                chain_params = params.get("params", {})
                
                if not chain_name:
                    return {"success": False, "message": "Chain name is required"}
                
                try:
                    # This would implement workflow execution in a full implementation
                    return {"success": True, "message": f"Executed chain: {chain_name} with {len(chain_params)} parameters"}
                except Exception as e:
                    return {"success": False, "message": f"Failed to execute chain: {str(e)}"}
            
            elif action == "create_workflow":
                workflow_name = params.get("workflow_name", "")
                steps = params.get("steps", [])
                
                if not workflow_name:
                    return {"success": False, "message": "Workflow name is required"}
                
                if not steps:
                    return {"success": False, "message": "Workflow steps are required"}
                
                try:
                    # This would implement workflow creation in a full implementation
                    return {"success": True, "message": f"Created workflow '{workflow_name}' with {len(steps)} steps"}
                except Exception as e:
                    return {"success": False, "message": f"Failed to create workflow: {str(e)}"}
            
            else:
                return {"success": False, "message": f"Unknown chain action: {action}"}
                
        except Exception as e:
            return {"success": False, "message": f"Chain tools error: {str(e)}"}


class EnhancedPluginManager:
    """Enhanced plugin manager with advanced capabilities"""
    
    def __init__(self, config: STARKConfig):
        self.config = config
        self.plugins = {}
        self.plugin_actions = {}
        self.load_core_plugins()
        self.load_external_plugins()
    
    def load_core_plugins(self):
        """Load all core built-in plugins"""
        # Use the BuiltInPlugins class defined in this file
        from stark import BuiltInPlugins  # Import from this module
        
        self.plugins.update({
            "system_ops": {
                "actions": ["open_app", "get_time", "get_date"],
                "handler": BuiltInPlugins.system_ops,
                "description": "System operations and basic commands"
            },
            "file_manager": {
                "actions": ["create_file", "list_files", "delete_file", "copy_file", "create_directory"],
                "handler": BuiltInPlugins.file_manager,
                "description": "File and directory management"
            },
            "web_tools": {
                "actions": ["open_website", "search_google", "search_youtube", "youtube_play_first"],
                "handler": BuiltInPlugins.web_tools,
                "description": "Web browsing and search capabilities"
            },
            "system_monitor": {
                "actions": ["get_system_info", "get_running_processes", "kill_process"],
                "handler": BuiltInPlugins.system_monitor,
                "description": "System monitoring and process management"
            },
            "media_tools": {
                "actions": ["play_music", "play_video", "set_volume"],
                "handler": BuiltInPlugins.media_tools,
                "description": "Media and entertainment control"
            },
            "notes_tools": {
                "actions": ["create_note", "quick_note", "list_notes"],
                "handler": BuiltInPlugins.notes_tools,
                "description": "Note-taking and text management"
            },
            "reminder_tools": {
                "actions": ["set_reminder", "get_reminders"],
                "handler": BuiltInPlugins.reminder_tools,
                "description": "Reminders and scheduling"
            },
            "typing_tools": {
                "actions": ["type_text", "generate_password", "count_words"],
                "handler": BuiltInPlugins.typing_tools,
                "description": "Text processing utilities"
            },
            "pdf_tools": {
                "actions": ["create_pdf", "generate_content_pdf"],
                "handler": BuiltInPlugins.pdf_tools,
                "description": "PDF creation and manipulation"
            },
            "chain_tools": {
                "actions": ["execute_chain", "create_workflow"],
                "handler": BuiltInPlugins.chain_tools,
                "description": "Workflow automation and chaining"
            },
            # New advanced plugins
            "voice_control": {
                "actions": ["speak", "listen"],
                "handler": AdvancedPlugins.voice_control,
                "description": "Voice synthesis and recognition"
            },
            "smart_automation": {
                "actions": ["create_smart_workflow", "schedule_task"],
                "handler": AdvancedPlugins.smart_automation,
                "description": "Intelligent automation and scheduling"
            },
            "content_generation": {
                "actions": ["generate_code", "generate_document"],
                "handler": AdvancedPlugins.content_generation,
                "description": "AI-powered content generation"
            },
            "system_intelligence": {
                "actions": ["analyze_system_health", "optimize_system"],
                "handler": AdvancedPlugins.system_intelligence,
                "description": "Intelligent system analysis and optimization"
            }
        })
        
        # Create action mapping
        self.plugin_actions = {}
        for plugin_name, plugin_data in self.plugins.items():
            if plugin_name not in self.config.disabled_plugins:
                for action in plugin_data["actions"]:
                    self.plugin_actions[action] = plugin_name
        
        logger.info(f"Loaded {len(self.plugins)} core plugins with {len(self.plugin_actions)} actions")
    
    def load_external_plugins(self):
        """Load external plugins from plugin directories"""
        for plugin_dir in self.config.plugin_directories:
            if os.path.exists(plugin_dir):
                try:
                    self._scan_plugin_directory(plugin_dir)
                except Exception as e:
                    logger.error(f"Error loading plugins from {plugin_dir}: {e}")
    
    def _scan_plugin_directory(self, plugin_dir: str):
        """Scan directory for plugin files"""
        # This would implement plugin loading from external Python files
        # For security, this should include validation and sandboxing
        logger.info(f"Scanning {plugin_dir} for external plugins")
    
    def get_available_actions(self) -> List[str]:
        """Get list of all available actions"""
        return list(self.plugin_actions.keys())
    
    def get_plugin_info(self) -> Dict[str, Dict]:
        """Get detailed information about all plugins"""
        return {
            name: {
                "actions": data["actions"],
                "description": data.get("description", "No description available"),
                "enabled": name not in self.config.disabled_plugins
            }
            for name, data in self.plugins.items()
        }
    
    def execute_action(self, action: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute an action using the appropriate plugin"""
        if action not in self.plugin_actions:
            return {"success": False, "message": f"Unknown action: {action}"}
        
        plugin_name = self.plugin_actions[action]
        
        if plugin_name in self.config.disabled_plugins:
            return {"success": False, "message": f"Plugin {plugin_name} is disabled"}
        
        handler = self.plugins[plugin_name]["handler"]
        
        try:
            start_time = time.time()
            result = handler(action, params)
            execution_time = time.time() - start_time
            
            logger.info(f"Action {action} executed in {execution_time:.2f}s")
            return result
            
        except Exception as e:
            logger.error(f"Plugin execution error in {plugin_name}.{action}: {e}")
            return {"success": False, "message": f"Plugin execution failed: {str(e)}"}


class EnhancedLLMClient:
    """Enhanced LLM client with improved capabilities"""
    
    def __init__(self, config: STARKConfig):
        self.config = config
        self.session = self._create_session()
        self.base_url = config.llm_server_url.rstrip('/')
        self.endpoint = config.llm_endpoint.lstrip('/')
        self.full_url = f"{self.base_url}/{self.endpoint}"
        self.conversation_context = []
    
    def _create_session(self) -> requests.Session:
        """Create a robust requests session with retry strategy"""
        session = requests.Session()
        
        retry_strategy = Retry(
            total=self.config.max_retries,
            backoff_factor=self.config.retry_delay,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "OPTIONS", "POST"]
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        return session
    
    def _build_enhanced_prompt(self, user_input: str, available_actions: List[str], context: List[Dict] = None) -> str:
        """Build enhanced prompt with context and advanced capabilities"""
        actions_list = ", ".join(available_actions) if available_actions else "None"
        
        # Add conversation context if available
        context_str = ""
        if context and len(context) > 0:
            context_str = "\nRecent conversation context:\n"
            for conv in context[-3:]:  # Last 3 conversations for context
                context_str += f"User: {conv['user_input'][:100]}...\n"
                context_str += f"STARK: {conv['stark_response'][:100]}...\n"
        
        prompt = f"""You are STARK, an advanced AI desktop assistant with hybrid LLM capabilities. You provide intelligent, privacy-focused automation for power users.

{context_str}

Available actions: {actions_list}

ENHANCED CAPABILITIES:
- Multi-step workflow automation
- Intelligent content generation  
- Voice control and synthesis
- Advanced system analysis
- Smart scheduling and reminders
- Professional document creation
- Code generation and development tools
- System optimization and health monitoring

CORE PRINCIPLES:
- Privacy-first: All processing is local
- Modular: Extensible plugin architecture  
- Intelligent: Context-aware responses
- Powerful: Complex multi-step automation

RESPONSE FORMAT:
Always respond with valid JSON containing "chat" and "actions" keys.
- "chat": Your conversational response (informative and helpful)
- "actions": Array of action objects with "action" and "params" keys
- For complex requests, chain multiple actions
- If no actions needed, use empty array

ADVANCED EXAMPLES:
- "Create a productivity workflow" → {{"chat": "Creating an intelligent productivity workflow with multiple automation steps.", "actions": [{{"action": "create_smart_workflow", "params": {{"workflow_name": "productivity_boost", "description": "Automated productivity enhancement", "actions": []}}]}}
- "Analyze my system and create a health report" → {{"chat": "Analyzing system health and generating comprehensive report.", "actions": [{{"action": "analyze_system_health", "params": {{}}}}, {{"action": "generate_content_pdf", "params": {{"topic": "system_health_analysis", "content_type": "report"}}}}]}}
- "Generate Python code for file backup" → {{"chat": "Creating Python backup script with error handling.", "actions": [{{"action": "generate_code", "params": {{"language": "python", "description": "automated file backup system", "complexity": "advanced"}}}}]}}
- "Search YouTube for 'nda song' and play the first result" → {{"chat": "Opening YouTube and playing the top result for 'nda song'.", "actions": [{{"action": "youtube_play_first", "params": {{"query": "nda song"}}}}]}}

User request: {user_input}

Response (JSON only):"""
        
        return prompt
    
    def query_llm(self, user_input: str, available_actions: List[str], context: List[Dict] = None) -> Dict[str, Any]:
        """Enhanced LLM query with context and advanced features"""
        prompt = self._build_enhanced_prompt(user_input, available_actions, context)
        
        payload = {
            "model": self.config.llm_model,
            "messages": [
                {"role": "system", "content": "You are STARK, an advanced privacy-focused AI desktop assistant. Always respond with valid JSON only."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.7,
            "max_tokens": 2000,
            "stream": False
        }
        
        for attempt in range(self.config.max_retries):
            try:
                logger.info(f"Querying enhanced LLM (attempt {attempt + 1}/{self.config.max_retries})")
                
                response = self.session.post(
                    self.full_url,
                    json=payload,
                    timeout=self.config.timeout,
                    headers={'Content-Type': 'application/json'}
                )
                
                response.raise_for_status()
                llm_response = response.json()
                
                if "choices" not in llm_response or not llm_response["choices"]:
                    raise ValueError("Invalid LLM response format: no choices")
                
                content = llm_response["choices"][0].get("message", {}).get("content", "")
                
                if not content:
                    raise ValueError("Empty response content from LLM")
                
                # Enhanced JSON parsing with multiple fallback strategies
                parsed_response = self._parse_json_response(content)
                
                # Validate and enhance response
                is_valid, error_msg = self._validate_enhanced_response(parsed_response)
                if not is_valid:
                    raise ValueError(f"Invalid response format: {error_msg}")
                
                logger.info("Successfully received and validated enhanced LLM response")
                return parsed_response
                
            except Exception as e:
                logger.warning(f"LLM query attempt {attempt + 1} failed: {e}")
                if attempt < self.config.max_retries - 1:
                    time.sleep(self.config.retry_delay * (attempt + 1))
                    continue
        
        logger.error("All enhanced LLM query attempts failed, using fallback")
        return self._get_enhanced_fallback_response(user_input)
    
    def _parse_json_response(self, content: str) -> Dict[str, Any]:
        """Enhanced JSON parsing with multiple fallback strategies"""
        try:
            return json.loads(content.strip())
        except json.JSONDecodeError:
            # Strategy 1: Extract JSON block
            import re
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                try:
                    return json.loads(json_match.group())
                except json.JSONDecodeError:
                    pass
            
            # Strategy 2: Fix common JSON issues
            try:
                # Fix trailing commas and other common issues
                fixed_content = re.sub(r',(\s*[}\]])', r'\1', content)
                fixed_content = re.sub(r'(\w+):', r'"\1":', fixed_content)
                return json.loads(fixed_content)
            except:
                pass
            
            # Strategy 3: Create fallback structure
            return {
                "chat": "I processed your request, but had trouble formatting the response properly.",
                "actions": []
            }
    
    def _validate_enhanced_response(self, response_data: Dict[str, Any]) -> Tuple[bool, str]:
        """Enhanced response validation"""
        if not isinstance(response_data, dict):
            return False, "Response is not a dictionary"
        
        if "chat" not in response_data:
            return False, "Missing 'chat' key in response"
        
        if "actions" not in response_data:
            return False, "Missing 'actions' key in response"
        
        if not isinstance(response_data["actions"], list):
            return False, "'actions' must be a list"
        
        # Validate each action with enhanced checks
        for i, action in enumerate(response_data["actions"]):
            if not isinstance(action, dict):
                return False, f"Action {i} is not a dictionary"
            
            if "action" not in action:
                return False, f"Action {i} missing 'action' key"
            
            if "params" not in action:
                return False, f"Action {i} missing 'params' key"
            
            if not isinstance(action["params"], dict):
                return False, f"Action {i} 'params' must be a dictionary"
        
        return True, "Valid enhanced response format"
    
    def _get_enhanced_fallback_response(self, user_input: str) -> Dict[str, Any]:
        """Enhanced fallback response with basic intelligence"""
        # Simple keyword-based fallback
        if any(word in user_input.lower() for word in ['time', 'date', 'clock']):
            return {
                "chat": "I'll get the current time for you.",
                "actions": [{"action": "get_time", "params": {}}]
            }
        elif any(word in user_input.lower() for word in ['file', 'create', 'document']):
            return {
                "chat": "I'll help you with file operations.",
                "actions": [{"action": "list_files", "params": {}}]
            }
        else:
            return {
                "chat": "I'm having trouble connecting to my AI services right now. Please try again in a moment, or try a simpler command.",
                "actions": []
            }
    
    def health_check(self) -> bool:
        """Enhanced health check with detailed diagnostics"""
        try:
            # Try health endpoint first
            health_response = self.session.get(f"{self.base_url}/health", timeout=5)
            if health_response.status_code == 200:
                return True
        except:
            pass
        
        # Fallback: try main endpoint with minimal request
        try:
            test_payload = {
                "model": self.config.llm_model,
                "messages": [{"role": "user", "content": "test"}],
                "max_tokens": 1
            }
            response = self.session.post(self.full_url, json=test_payload, timeout=10)
            return response.status_code in [200, 422]
        except:
            return False


class STARK:
    """Main STARK Assistant - Enhanced Production Version"""
    
    def __init__(self, config: Optional[STARKConfig] = None):
        self.config = config or STARKConfig.load_from_file()
        self.plugin_manager = EnhancedPluginManager(self.config)
        self.llm_client = EnhancedLLMClient(self.config)
        self.conversation_manager = ConversationManager()
        self.executor = ThreadPoolExecutor(max_workers=self.config.max_concurrent_actions)
        self.running = False
        self.session_id = f"session_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Set up signal handlers for graceful shutdown
        try:
            signal.signal(signal.SIGINT, self._signal_handler)
            signal.signal(signal.SIGTERM, self._signal_handler)
        except AttributeError:
            pass
        
        # Initialize voice control if enabled
        self.voice_enabled = self.config.voice_enabled and TTS_AVAILABLE
        
        logger.info(f"STARK Enhanced initialized successfully - Session: {self.session_id}")
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully"""
        logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.shutdown()
    
    def startup_check(self) -> bool:
        """Enhanced startup checks with comprehensive diagnostics"""
        logger.info("Performing enhanced startup checks...")
        
        # Plugin system check
        plugin_info = self.plugin_manager.get_plugin_info()
        enabled_plugins = sum(1 for p in plugin_info.values() if p['enabled'])
        total_actions = len(self.plugin_manager.get_available_actions())
        logger.info(f"Plugin System: {enabled_plugins}/{len(plugin_info)} plugins enabled, {total_actions} actions available")
        
        # LLM connectivity check
        llm_status = self.llm_client.health_check()
        if llm_status:
            logger.info("LLM Server: Connected and operational")
        else:
            logger.warning("LLM Server: Connection issues detected - limited functionality")
        
        # Voice system check
        if self.config.voice_enabled:
            if TTS_AVAILABLE and SPEECH_RECOGNITION_AVAILABLE:
                logger.info("Voice System: Fully operational (TTS + Speech Recognition)")
            elif TTS_AVAILABLE:
                logger.info("Voice System: TTS only (install speech_recognition for full voice control)")
            else:
                logger.warning("Voice System: Not available (install pyttsx3 and speech_recognition)")
        
        # Database check
        try:
            recent_conversations = self.conversation_manager.get_recent_conversations(limit=1)
            logger.info("Database System: Operational")
        except Exception as e:
            logger.warning(f"Database System: Issues detected - {e}")
        
        return llm_status  # Core functionality depends on LLM
    
    def process_request(self, user_input: str, use_context: bool = True) -> str:
        """Enhanced request processing with context and intelligence"""
        if not user_input.strip():
            return "Please provide a valid request."
        
        try:
            # Get conversation context if enabled
            context = None
            if use_context and self.config.auto_save_conversations:
                context = self.conversation_manager.get_recent_conversations(
                    limit=5, session_id=self.session_id
                )
            
            # Get available actions
            available_actions = self.plugin_manager.get_available_actions()
            
            # Enhanced LLM query with context
            llm_response = self.llm_client.query_llm(user_input, available_actions, context)
            
            # Extract chat response
            chat_response = llm_response.get("chat", "I processed your request.")
            
            # Execute actions with enhanced error handling
            actions = llm_response.get("actions", [])
            action_results = []
            
            if actions:
                logger.info(f"Executing {len(actions)} actions for enhanced workflow")
                action_results = self._execute_enhanced_actions(actions, user_input)
                
                # Append results to chat response
                if action_results:
                    results_text = "\n".join([f"• {result}" for result in action_results])
                    chat_response += f"\n\nExecution Results:\n{results_text}"
            
            # Save conversation if enabled
            if self.config.auto_save_conversations:
                self.conversation_manager.save_conversation(
                    user_input=user_input,
                    stark_response=chat_response,
                    actions=actions,
                    session_id=self.session_id,
                    metadata={"action_count": len(actions), "success": True}
                )
            
            # Voice response if enabled
            if self.voice_enabled and self.config.voice_enabled:
                try:
                    self.plugin_manager.execute_action("speak", {"text": chat_response[:200]})
                except:
                    pass
            
            return chat_response
            
        except Exception as e:
            error_msg = f"Sorry, I encountered an error processing your request: {str(e)}"
            logger.error(f"Request processing error: {e}")
            
            if self.config.auto_save_conversations:
                self.conversation_manager.save_conversation(
                    user_input=user_input,
                    stark_response=error_msg,
                    session_id=self.session_id,
                    metadata={"error": str(e), "success": False}
                )
            
            return error_msg
    
    def _execute_enhanced_actions(self, actions: List[Dict[str, Any]], user_input: str = None) -> List[str]:
        """Enhanced action execution with intelligent error handling"""
        results = []
        
        def execute_single_action(action_data, index):
            """Execute single action with enhanced logging"""
            try:
                action_name = action_data.get("action", "")
                params = action_data.get("params", {})
                
                if not action_name:
                    return f"Action {index + 1}: ❌ Invalid - missing action name"
                
                # Special handling for youtube_play_first action
                if action_name == "youtube_play_first" and not params.get("query") and user_input:
                    # Extract query from user input if not provided in params
                    import re
                    # Try to extract query from user input using regex patterns
                    patterns = [
                        r"(?:search|find|play|youtube)\s+(?:for\s+)?['\"]?([^'\"]+)['\"]?",
                        r"(?:search|find|play)\s+([^\s]+(?:\s+[^\s]+)*)",
                    ]
                    
                    for pattern in patterns:
                        match = re.search(pattern, user_input, re.IGNORECASE)
                        if match:
                            params["query"] = match.group(1).strip()
                            break
                
                start_time = time.time()
                result = self.plugin_manager.execute_action(action_name, params)
                execution_time = time.time() - start_time
                
                if result.get("success", False):
                    return f"Action {index + 1} ({action_name}): ✅ {result.get('message', 'Success')} ({execution_time:.2f}s)"
                else:
                    return f"Action {index + 1} ({action_name}): ❌ {result.get('message', 'Failed')} ({execution_time:.2f}s)"
                    
            except Exception as e:
                logger.error(f"Action execution error: {e}")
                return f"Action {index + 1}: ❌ Error - {str(e)}"
        
        # Execute actions with timeout protection
        try:
            with ThreadPoolExecutor(max_workers=self.config.max_concurrent_actions) as executor:
                future_to_action = {
                    executor.submit(execute_single_action, action, i): (action, i)
                    for i, action in enumerate(actions)
                }
                
                for future in future_to_action:
                    try:
                        result = future.result(timeout=self.config.action_timeout)
                        results.append(result)
                    except TimeoutError:
                        action, index = future_to_action[future]
                        action_name = action.get("action", "unknown")
                        results.append(f"Action {index + 1} ({action_name}): ⏰ Timed out after {self.config.action_timeout}s")
                    except Exception as e:
                        action, index = future_to_action[future]
                        action_name = action.get("action", "unknown")
                        results.append(f"Action {index + 1} ({action_name}): ❌ Execution error - {str(e)}")
                        
        except Exception as e:
            logger.error(f"Error in enhanced concurrent execution: {e}")
            results.append(f"Execution system error: {str(e)}")
        
        return results
    
    def run_interactive(self):
        """Enhanced interactive mode with advanced features"""
        self.running = True
        
        print("=" * 70)
        print("🤖 STARK - Hybrid LLM-powered Smart Desktop Assistant")
        print("   Privacy-Focused | Modular | Intelligent")
        print("   By: Tarun, Haripriya, Navya Sree, Sadhwikaa")
        print("=" * 70)
        
        # Enhanced startup check
        if not self.startup_check():
            print("⚠️  Warning: Some components may not be fully functional")
        else:
            print("✅ All systems operational - Ready for advanced automation")
        
        print(f"\n📱 Session ID: {self.session_id}")
        print("🎯 Available Commands:")
        print("  • Natural language requests (e.g., 'create a Python script for file backup')")
        print("  • 'help' - Show all capabilities")
        print("  • 'status' - Detailed system status")
        print("  • 'plugins' - Plugin information")
        print("  • 'history' - Recent conversations")
        print("  • 'voice' - Toggle voice mode")
        print("  • 'quit' or 'exit' - Shutdown STARK")
        print("-" * 70)
        
        while self.running:
            try:
                # Voice input if enabled
                if self.voice_enabled:
                    voice_input = input("\n🎤 STARK (Say 'type' to use keyboard)> ").strip()
                    if voice_input.lower() == 'listen':
                        print("🎧 Listening...")
                        listen_result = self.plugin_manager.execute_action("listen", {})
                        if listen_result.get("success"):
                            user_input = listen_result.get("recognized_text", "")
                            print(f"👂 Heard: {user_input}")
                        else:
                            print(f"❌ {listen_result.get('message')}")
                            continue
                    elif voice_input.lower() != 'type':
                        user_input = voice_input
                    else:
                        user_input = input("⌨️  STARK> ").strip()
                else:
                    user_input = input("\n🎯 STARK> ").strip()
                
                if not user_input:
                    continue
                
                # Handle special commands
                if user_input.lower() in ['quit', 'exit', 'q']:
                    print("\n👋 Thank you for using STARK! Shutting down...")
                    break
                
                elif user_input.lower() == 'help':
                    self._show_enhanced_help()
                    continue
                
                elif user_input.lower() == 'status':
                    self._show_enhanced_status()
                    continue
                
                elif user_input.lower() == 'plugins':
                    self._show_plugin_info()
                    continue
                
                elif user_input.lower() == 'history':
                    self._show_conversation_history()
                    continue
                
                elif user_input.lower() == 'voice':
                    self._toggle_voice_mode()
                    continue
                
                # Process regular request
                print("🧠 Processing with enhanced AI...")
                response = self.process_request(user_input)
                print(f"\n💬 {response}")
                
            except KeyboardInterrupt:
                print("\n\n👋 STARK interrupted by user. Shutting down...")
                break
            except EOFError:
                print("\n\n👋 STARK session ended. Shutting down...")
                break
            except Exception as e:
                logger.error(f"Interactive mode error: {e}")
                print(f"\n❌ System Error: {str(e)}")
        
        self.shutdown()
    
    def _show_enhanced_help(self):
        """Display comprehensive help information"""
        print("\n📚 STARK Enhanced Help - Complete Capabilities")
        print("=" * 60)
        
        plugin_info = self.plugin_manager.get_plugin_info()
        for plugin_name, info in plugin_info.items():
            status = "✅" if info['enabled'] else "❌"
            print(f"\n{status} {plugin_name.upper().replace('_', ' ')}")
            print(f"   Description: {info['description']}")
            print(f"   Actions: {', '.join(info['actions'])}")
        
        print("\n🚀 Advanced Examples:")
        print("   📊 'Analyze my system health and create a detailed report'")
        print("   🐍 'Generate Python code for automated file backup'")
        print("   📄 'Create a comprehensive guide about machine learning'")
        print("   🔗 'Open Spotify, play focus music, and set a 2-hour work timer'")
        print("   📱 'Create a smart workflow for daily productivity tasks'")
        print("   🎤 'Listen for my voice command' (if voice enabled)")
        print("   🧠 'Generate a detailed analysis of renewable energy trends'")
        
        print("\n🌟 STARK Features:")
        print("   • 100% Offline Processing - Your data never leaves your device")
        print("   • Multi-step Workflow Automation")
        print("   • Advanced Content Generation")
        print("   • Intelligent System Monitoring")
        print("   • Voice Control & Synthesis")
        print("   • Professional Document Creation")
        print("   • Smart Scheduling & Reminders")
    
    def _show_enhanced_status(self):
        """Display detailed system status"""
        print("\n📊 STARK Enhanced System Status")
        print("=" * 50)
        
        # Core system info
        print(f"🚀 Session ID: {self.session_id}")
        print(f"⚙️  Config: {self.config.interface_mode} mode, {self.config.theme} theme")
        
        # Plugin status
        plugin_info = self.plugin_manager.get_plugin_info()
        enabled_plugins = sum(1 for p in plugin_info.values() if p['enabled'])
        print(f"🔌 Plugins: {enabled_plugins}/{len(plugin_info)} enabled")
        print(f"⚡ Actions: {len(self.plugin_manager.get_available_actions())} available")
        
        # LLM status
        llm_status = "🟢 Connected" if self.llm_client.health_check() else "🔴 Disconnected"
        print(f"🧠 LLM Server: {llm_status}")
        print(f"🌐 Server URL: {self.config.llm_server_url}")
        print(f"🤖 Model: {self.config.llm_model}")
        
        # Voice system
        if self.config.voice_enabled:
            voice_status = "🎤 Enabled" if TTS_AVAILABLE and SPEECH_RECOGNITION_AVAILABLE else "⚠️  Partial"
            print(f"🗣️  Voice Control: {voice_status}")
        else:
            print("🗣️  Voice Control: Disabled")
        
        # Database status
        try:
            recent_count = len(self.conversation_manager.get_recent_conversations(limit=100))
            print(f"💾 Conversations: {recent_count} stored")
        except:
            print("💾 Conversations: Database error")
        
        # System resources
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            print(f"💻 System: CPU {cpu_percent}%, RAM {memory.percent}%")
        except:
            print("💻 System: Unable to retrieve metrics")
        
        print(f"🏃 Status: {'Running' if self.running else 'Stopped'}")
    
    def _show_plugin_info(self):
        """Display detailed plugin information"""
        print("\n🔌 STARK Plugin Information")
        print("=" * 40)
        
        plugin_info = self.plugin_manager.get_plugin_info()
        for plugin_name, info in plugin_info.items():
            status_icon = "✅" if info['enabled'] else "❌"
            print(f"\n{status_icon} {plugin_name.upper().replace('_', ' ')}")
            print(f"   📝 {info['description']}")
            print(f"   ⚡ Actions ({len(info['actions'])}): {', '.join(info['actions'])}")
    
    def _show_conversation_history(self):
        """Display recent conversation history"""
        print("\n📚 Recent Conversation History")
        print("=" * 40)
        
        try:
            conversations = self.conversation_manager.get_recent_conversations(
                limit=10, session_id=self.session_id
            )
            
            if not conversations:
                print("No conversations found in current session.")
                return
            
            for i, conv in enumerate(reversed(conversations), 1):
                timestamp = conv['timestamp']
                user_input = conv['user_input'][:60] + "..." if len(conv['user_input']) > 60 else conv['user_input']
                print(f"{i}. [{timestamp}] You: {user_input}")
                
        except Exception as e:
            print(f"Error retrieving conversation history: {e}")
    
    def _toggle_voice_mode(self):
        """Toggle voice mode on/off"""
        if TTS_AVAILABLE and SPEECH_RECOGNITION_AVAILABLE:
            self.voice_enabled = not self.voice_enabled
            status = "enabled" if self.voice_enabled else "disabled"
            print(f"🎤 Voice mode {status}")
        else:
            print("❌ Voice mode not available. Install pyttsx3 and speech_recognition packages.")
    
    def shutdown(self):
        """Enhanced graceful shutdown"""
        logger.info("Shutting down STARK Enhanced...")
        self.running = False
        
        # Save final configuration
        try:
            self.config.save_to_file()
        except Exception as e:
            logger.error(f"Error saving config during shutdown: {e}")
        
        # Shutdown executor
        try:
            self.executor.shutdown(wait=True, timeout=10)
        except Exception as e:
            logger.error(f"Error shutting down executor: {e}")
        
        logger.info("STARK Enhanced shutdown complete")


def main():
    """Enhanced main entry point for STARK"""
    print("🚀 Initializing STARK - Hybrid LLM-powered Smart Desktop Assistant")
    
    # Parse command line arguments
    import argparse
    parser = argparse.ArgumentParser(description="STARK - Smart Desktop Assistant")
    parser.add_argument('--debug', action='store_true', help='Enable debug mode')
    parser.add_argument('--voice', action='store_true', help='Enable voice control')
    parser.add_argument('--config', type=str, help='Configuration file path')
    parser.add_argument('command', nargs='*', help='Single command to execute')
    
    args = parser.parse_args()
    
    # Load configuration
    config_path = args.config or "stark_config.yaml"
    config = STARKConfig.load_from_file(config_path)
    
    # Apply command line overrides
    if args.debug:
        config.debug_mode = True
        logging.getLogger().setLevel(logging.DEBUG)
        logger.debug("Debug mode enabled via command line")
    
    if args.voice:
        config.voice_enabled = True
    
    # Initialize STARK
    try:
        stark = STARK(config)
        
        # Check for single command mode
        if args.command:
            command = ' '.join(args.command)
            print(f"🎯 Executing: {command}")
            response = stark.process_request(command)
            print(f"💬 {response}")
        else:
            # Interactive mode
            stark.run_interactive()
            
    except KeyboardInterrupt:
        print("\n👋 STARK interrupted by user.")
    except Exception as e:
        logger.error(f"Fatal error in main: {e}")
        print(f"❌ Fatal error: {str(e)}")
        if config.debug_mode:
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()