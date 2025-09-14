"""
STARK GUI System - Complete Floating Bot Interface
A complete GUI system that provides a floating bot overlay for STARK

Requirements:
pip install pillow pystray
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import threading
import queue
import time
import json
import os
import sys
from pathlib import Path
from typing import Optional, Callable
import logging
from datetime import datetime

# System tray imports
try:
    import pystray
    from pystray import MenuItem as item
    from PIL import Image, ImageDraw
    TRAY_AVAILABLE = True
except ImportError:
    TRAY_AVAILABLE = False
    print("Warning: pystray and PIL not available. Install with: pip install pillow pystray")

# Import your main STARK system
try:
    from stark import STARK, STARKConfig
    STARK_AVAILABLE = True
except ImportError:
    STARK_AVAILABLE = False
    print("Warning: STARK core not found. Using mock implementation.")

logger = logging.getLogger(__name__)


class MockSTARK:
    """Mock STARK implementation for testing without the main system"""
    
    def __init__(self, config=None):
        self.running = True
    
    def process_request(self, user_input: str) -> str:
        # Simulate processing delay
        time.sleep(1)
        return f"Mock response to: {user_input}"
    
    def startup_check(self) -> bool:
        return True
    
    def shutdown(self):
        self.running = False


class FloatingBotWidget:
    """Small floating bot icon that can be clicked to expand"""
    
    def __init__(self, main_app, size=60):
        self.main_app = main_app
        self.size = size
        self.is_dragging = False
        self.drag_start_x = 0
        self.drag_start_y = 0
        
        # Create the floating window
        self.root = tk.Toplevel()
        self.root.title("STARK Bot")
        self.root.geometry(f"{size}x{size}")
        self.root.overrideredirect(True)  # Remove window decorations
        self.root.attributes("-topmost", True)  # Always on top
        self.root.attributes("-alpha", 0.8)  # Semi-transparent
        
        # Position in bottom-right corner by default
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = screen_width - size - 20
        y = screen_height - size - 100
        self.root.geometry(f"{size}x{size}+{x}+{y}")
        
        # Create the bot icon
        self.canvas = tk.Canvas(
            self.root,
            width=size,
            height=size,
            bg="#2c3e50",
            highlightthickness=0
        )
        self.canvas.pack(fill="both", expand=True)
        
        # Draw the bot icon
        self.draw_bot_icon()
        
        # Bind events
        self.canvas.bind("<Button-1>", self.on_click)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.canvas.bind("<Enter>", self.on_hover_enter)
        self.canvas.bind("<Leave>", self.on_hover_leave)
        
        # Bind to root as well for dragging
        self.root.bind("<Button-1>", self.on_click)
        self.root.bind("<B1-Motion>", self.on_drag)
        self.root.bind("<ButtonRelease-1>", self.on_release)
    
    def draw_bot_icon(self):
        """Draw a simple bot icon"""
        self.canvas.delete("all")
        
        # Bot body (circle)
        margin = 8
        self.canvas.create_oval(
            margin, margin, 
            self.size - margin, self.size - margin,
            fill="#3498db", outline="#2980b9", width=2
        )
        
        # Bot eyes
        eye_size = 6
        eye_y = self.size // 3
        left_eye_x = self.size // 3
        right_eye_x = 2 * self.size // 3
        
        self.canvas.create_oval(
            left_eye_x - eye_size//2, eye_y - eye_size//2,
            left_eye_x + eye_size//2, eye_y + eye_size//2,
            fill="white", outline="white"
        )
        
        self.canvas.create_oval(
            right_eye_x - eye_size//2, eye_y - eye_size//2,
            right_eye_x + eye_size//2, eye_y + eye_size//2,
            fill="white", outline="white"
        )
        
        # Bot mouth (smile)
        mouth_y = 2 * self.size // 3
        self.canvas.create_arc(
            self.size // 4, mouth_y - 5,
            3 * self.size // 4, mouth_y + 10,
            start=0, extent=180, fill="white", outline="white", width=2
        )
        
        # Status indicator (small dot in corner)
        status_color = "#27ae60" if self.main_app.stark_ready else "#e74c3c"
        self.canvas.create_oval(
            self.size - 15, 5, self.size - 5, 15,
            fill=status_color, outline=status_color
        )
    
    def on_hover_enter(self, event):
        """Handle mouse enter"""
        self.root.attributes("-alpha", 1.0)
    
    def on_hover_leave(self, event):
        """Handle mouse leave"""
        self.root.attributes("-alpha", 0.8)
    
    def on_click(self, event):
        """Handle click start"""
        self.drag_start_x = event.x_root
        self.drag_start_y = event.y_root
        self.is_dragging = False
    
    def on_drag(self, event):
        """Handle dragging"""
        # Calculate distance moved
        dx = event.x_root - self.drag_start_x
        dy = event.y_root - self.drag_start_y
        
        if abs(dx) > 5 or abs(dy) > 5:  # Drag threshold
            self.is_dragging = True
            
            # Move window
            x = self.root.winfo_x() + dx
            y = self.root.winfo_y() + dy
            self.root.geometry(f"{self.size}x{self.size}+{x}+{y}")
            
            self.drag_start_x = event.x_root
            self.drag_start_y = event.y_root
    
    def on_release(self, event):
        """Handle click release"""
        if not self.is_dragging:
            # It was a click, not a drag - show main interface
            self.main_app.toggle_chat_interface()
        self.is_dragging = False
    
    def update_status(self, ready: bool):
        """Update the status indicator"""
        self.draw_bot_icon()
    
    def hide(self):
        """Hide the floating bot"""
        self.root.withdraw()
    
    def show(self):
        """Show the floating bot"""
        self.root.deiconify()


class ChatInterface:
    """Expandable chat interface window"""
    
    def __init__(self, main_app):
        self.main_app = main_app
        self.is_visible = False
        
        # Create the chat window
        self.root = tk.Toplevel()
        self.root.title("STARK Assistant")
        self.root.geometry("400x350")
        self.root.overrideredirect(True)  # Remove window decorations
        self.root.attributes("-topmost", True)  # Always on top
        self.root.attributes("-alpha", 0.95)
        
        # Initially hidden
        self.root.withdraw()
        
        # Create the interface
        self.create_interface()
        
        # Bind events
        self.root.bind("<FocusOut>", self.on_focus_out)
    
    def create_interface(self):
        """Create the chat interface"""
        # Main frame with rounded appearance
        main_frame = tk.Frame(self.root, bg="#2c3e50", padx=2, pady=2)
        main_frame.pack(fill="both", expand=True)
        
        content_frame = tk.Frame(main_frame, bg="#ecf0f1", padx=10, pady=10)
        content_frame.pack(fill="both", expand=True)
        
        # Header
        header_frame = tk.Frame(content_frame, bg="#ecf0f1")
        header_frame.pack(fill="x", pady=(0, 10))
        
        # Title
        title_label = tk.Label(
            header_frame, 
            text="STARK Assistant", 
            font=("Arial", 12, "bold"),
            bg="#ecf0f1",
            fg="#2c3e50"
        )
        title_label.pack(side="left")
        
        # Status indicator
        self.status_label = tk.Label(
            header_frame,
            text="●",
            font=("Arial", 12),
            bg="#ecf0f1",
            fg="#27ae60" if self.main_app.stark_ready else "#e74c3c"
        )
        self.status_label.pack(side="right")
        
        # Close button
        close_btn = tk.Button(
            header_frame,
            text="×",
            font=("Arial", 12, "bold"),
            width=3,
            command=self.hide,
            bg="#e74c3c",
            fg="white",
            relief="flat"
        )
        close_btn.pack(side="right", padx=(5, 0))
        
        # Chat display area
        chat_frame = tk.Frame(content_frame, bg="#ecf0f1")
        chat_frame.pack(fill="both", expand=True, pady=(0, 10))
        
        self.chat_display = tk.Text(
            chat_frame,
            height=12,
            width=50,
            state="disabled",
            font=("Consolas", 9),
            bg="#ffffff",
            fg="#2c3e50",
            wrap="word",
            relief="flat",
            padx=8,
            pady=8
        )
        
        # Scrollbar for chat
        scrollbar = tk.Scrollbar(chat_frame, command=self.chat_display.yview)
        self.chat_display.config(yscrollcommand=scrollbar.set)
        
        self.chat_display.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Input frame
        input_frame = tk.Frame(content_frame, bg="#ecf0f1")
        input_frame.pack(fill="x", pady=(0, 10))
        
        # Input field
        self.input_field = tk.Entry(
            input_frame,
            font=("Arial", 10),
            relief="flat",
            bg="#ffffff",
            fg="#2c3e50",
            insertbackground="#2c3e50"
        )
        self.input_field.pack(side="left", fill="x", expand=True, padx=(0, 5), ipady=5)
        self.input_field.bind("<Return>", self.send_message)
        self.input_field.bind("<Up>", self.previous_command)
        self.input_field.bind("<Down>", self.next_command)
        
        # Send button
        self.send_btn = tk.Button(
            input_frame,
            text="Send",
            command=self.send_message,
            bg="#3498db",
            fg="white",
            relief="flat",
            font=("Arial", 9, "bold"),
            padx=15
        )
        self.send_btn.pack(side="right")
        
        # Quick actions frame
        actions_frame = tk.Frame(content_frame, bg="#ecf0f1")
        actions_frame.pack(fill="x")
        
        # Quick action buttons
        quick_actions = [
            ("Time", "what time is it?"),
            ("Files", "list files"),
            ("System", "system status"),
            ("Help", "help")
        ]
        
        for text, command in quick_actions:
            btn = tk.Button(
                actions_frame,
                text=text,
                width=8,
                command=lambda cmd=command: self.quick_action(cmd),
                bg="#95a5a6",
                fg="white",
                relief="flat",
                font=("Arial", 8)
            )
            btn.pack(side="left", padx=2)
        
        # Command history
        self.command_history = []
        self.history_index = -1
        
        # Add initial message
        self.add_message("STARK", "Hello! I'm ready to assist you. What can I do for you?", "#3498db")
    
    def add_message(self, sender: str, message: str, color: str = "#2c3e50"):
        """Add a message to the chat display"""
        self.chat_display.config(state="normal")
        
        # Add timestamp
        timestamp = datetime.now().strftime("%H:%M")
        
        # Add sender and message
        self.chat_display.insert("end", f"[{timestamp}] {sender}: ", ("sender",))
        self.chat_display.insert("end", f"{message}\n\n", ("message",))
        
        # Configure tags for styling
        self.chat_display.tag_config("sender", foreground=color, font=("Arial", 9, "bold"))
        self.chat_display.tag_config("message", foreground="#2c3e50")
        
        # Scroll to bottom
        self.chat_display.see("end")
        self.chat_display.config(state="disabled")
    
    def send_message(self, event=None):
        """Send message to STARK"""
        message = self.input_field.get().strip()
        if not message:
            return
        
        # Add to history
        if message not in self.command_history:
            self.command_history.append(message)
        self.history_index = len(self.command_history)
        
        # Clear input
        self.input_field.delete(0, "end")
        
        # Add user message to chat
        self.add_message("You", message, "#8e44ad")
        
        # Disable send button during processing
        self.send_btn.config(state="disabled", text="...")
        self.input_field.config(state="disabled")
        
        # Process in background
        threading.Thread(
            target=self.process_message,
            args=(message,),
            daemon=True
        ).start()
    
    def process_message(self, message: str):
        """Process message with STARK in background thread"""
        try:
            response = self.main_app.process_stark_request(message)
            
            # Update UI in main thread
            self.root.after(0, self.handle_response, response)
            
        except Exception as e:
            error_msg = f"Error: {str(e)}"
            self.root.after(0, self.handle_response, error_msg)
    
    def handle_response(self, response: str):
        """Handle STARK response in main thread"""
        # Add response to chat
        self.add_message("STARK", response, "#27ae60")
        
        # Re-enable input
        self.send_btn.config(state="normal", text="Send")
        self.input_field.config(state="normal")
        self.input_field.focus()
    
    def quick_action(self, command: str):
        """Execute a quick action"""
        self.input_field.delete(0, "end")
        self.input_field.insert(0, command)
        self.send_message()
    
    def previous_command(self, event):
        """Navigate to previous command in history"""
        if self.command_history and self.history_index > 0:
            self.history_index -= 1
            self.input_field.delete(0, "end")
            self.input_field.insert(0, self.command_history[self.history_index])
    
    def next_command(self, event):
        """Navigate to next command in history"""
        if self.command_history and self.history_index < len(self.command_history) - 1:
            self.history_index += 1
            self.input_field.delete(0, "end")
            self.input_field.insert(0, self.command_history[self.history_index])
        elif self.history_index == len(self.command_history) - 1:
            self.history_index = len(self.command_history)
            self.input_field.delete(0, "end")
    
    def show(self, x: int = None, y: int = None):
        """Show the chat interface"""
        if x is not None and y is not None:
            # Position near the bot
            self.root.geometry(f"400x350+{x}+{y}")
        
        self.root.deiconify()
        self.root.lift()
        self.input_field.focus()
        self.is_visible = True
    
    def hide(self):
        """Hide the chat interface"""
        self.root.withdraw()
        self.is_visible = False
    
    def toggle(self):
        """Toggle chat interface visibility"""
        if self.is_visible:
            self.hide()
        else:
            self.show()
    
    def on_focus_out(self, event):
        """Handle focus out - auto-hide after delay"""
        # Don't hide immediately, give user time to click back
        self.root.after(5000, self.auto_hide)
    
    def auto_hide(self):
        """Auto-hide if still not focused"""
        try:
            if self.root.focus_get() is None and self.is_visible:
                self.hide()
        except:
            pass
    
    def update_status(self, ready: bool):
        """Update status indicator"""
        color = "#27ae60" if ready else "#e74c3c"
        self.status_label.config(fg=color)


class SystemTrayManager:
    """Manages system tray icon and menu"""
    
    def __init__(self, main_app):
        self.main_app = main_app
        self.icon = None
        
        if not TRAY_AVAILABLE:
            logger.warning("System tray not available")
            return
        
        # Create tray icon
        self.create_icon()
    
    def create_icon(self):
        """Create system tray icon"""
        # Create a simple icon image
        width, height = 64, 64
        image = Image.new('RGBA', (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        
        # Draw bot icon
        draw.ellipse([8, 8, width-8, height-8], fill=(52, 152, 219, 255), outline=(41, 128, 185, 255))
        
        # Eyes
        draw.ellipse([18, 20, 26, 28], fill=(255, 255, 255, 255))
        draw.ellipse([38, 20, 46, 28], fill=(255, 255, 255, 255))
        
        # Smile
        draw.arc([20, 35, 44, 50], start=0, end=180, fill=(255, 255, 255, 255), width=2)
        
        # Create menu
        menu = pystray.Menu(
            item('Show STARK', self.show_interface),
            item('Hide Bot', self.toggle_bot_visibility),
            pystray.Menu.SEPARATOR,
            item('Settings', self.show_settings),
            item('About', self.show_about),
            pystray.Menu.SEPARATOR,
            item('Quit', self.quit_application)
        )
        
        self.icon = pystray.Icon("STARK", image, "STARK Assistant", menu)
    
    def start(self):
        """Start the system tray icon"""
        if self.icon:
            threading.Thread(target=self.icon.run, daemon=True).start()
    
    def stop(self):
        """Stop the system tray icon"""
        if self.icon:
            self.icon.stop()
    
    def show_interface(self):
        """Show the chat interface"""
        self.main_app.show_chat_interface()
    
    def toggle_bot_visibility(self):
        """Toggle bot visibility"""
        self.main_app.toggle_bot_visibility()
    
    def show_settings(self):
        """Show settings dialog"""
        self.main_app.show_settings()
    
    def show_about(self):
        """Show about dialog"""
        messagebox.showinfo(
            "About STARK",
            "STARK - Smart Desktop Assistant\n\n"
            "Version: 1.0.0\n"
            "A privacy-focused AI assistant\n"
            "that runs completely offline.\n\n"
            "By: Tarun, Haripriya, Navya Sree, Sadhwikaa"
        )
    
    def quit_application(self):
        """Quit the application"""
        self.main_app.quit()


class STARKGUIApp:
    """Main GUI application controller"""
    
    def __init__(self):
        # Initialize logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        # Create hidden root window
        self.root = tk.Tk()
        self.root.withdraw()  # Hide the main window
        
        # Initialize STARK system
        self.stark_ready = False
        self.stark = None
        self.start_minimized = False
        self.initialize_stark()
        
        # Create GUI components
        self.floating_bot = FloatingBotWidget(self)
        self.chat_interface = ChatInterface(self)
        
        # Initialize system tray
        self.tray_manager = SystemTrayManager(self) if TRAY_AVAILABLE else None
        
        # Application state
        self.is_running = True
        
        # Start system tray
        if self.tray_manager:
            self.tray_manager.start()
        
        # Bind close event
        self.root.protocol("WM_DELETE_WINDOW", self.quit)
        
        logger.info("STARK GUI Application initialized")
    
    def initialize_stark(self):
        """Initialize the STARK system"""
        try:
            if STARK_AVAILABLE:
                # Load configuration
                config = STARKConfig.load_from_file()
                self.stark = STARK(config)
                
                # Perform startup check in background
                threading.Thread(target=self.startup_check, daemon=True).start()
            else:
                # Use mock for testing
                self.stark = MockSTARK()
                self.stark_ready = True
                logger.info("Using mock STARK implementation")
                
        except Exception as e:
            logger.error(f"Failed to initialize STARK: {e}")
            self.stark = MockSTARK()
            self.stark_ready = False
    
    def startup_check(self):
        """Perform STARK startup check"""
        try:
            self.stark_ready = self.stark.startup_check()
            logger.info(f"STARK startup check: {'Success' if self.stark_ready else 'Failed'}")
            
            # Update UI components
            self.root.after(0, self.update_status_indicators)
            
        except Exception as e:
            logger.error(f"STARK startup check failed: {e}")
            self.stark_ready = False
    
    def update_status_indicators(self):
        """Update status indicators in UI"""
        self.floating_bot.update_status(self.stark_ready)
        self.chat_interface.update_status(self.stark_ready)
    
    def process_stark_request(self, message: str) -> str:
        """Process a request through STARK"""
        try:
            if self.stark and self.stark_ready:
                return self.stark.process_request(message)
            else:
                return "STARK is not ready. Please check the system status."
        except Exception as e:
            logger.error(f"Error processing STARK request: {e}")
            return f"Error processing request: {str(e)}"
    
    def toggle_chat_interface(self):
        """Toggle the chat interface visibility"""
        if self.chat_interface.is_visible:
            self.chat_interface.hide()
        else:
            # Position chat interface near the bot
            bot_x = self.floating_bot.root.winfo_x()
            bot_y = self.floating_bot.root.winfo_y()
            
            # Calculate position to avoid going off screen
            screen_width = self.root.winfo_screenwidth()
            screen_height = self.root.winfo_screenheight()
            
            chat_x = max(0, min(bot_x - 200, screen_width - 400))
            chat_y = max(0, min(bot_y - 175, screen_height - 350))
            
            self.chat_interface.show(chat_x, chat_y)
    
    def show_chat_interface(self):
        """Show the chat interface"""
        if not self.chat_interface.is_visible:
            self.toggle_chat_interface()
    
    def toggle_bot_visibility(self):
        """Toggle floating bot visibility"""
        try:
            if self.floating_bot.root.winfo_viewable():
                self.floating_bot.hide()
            else:
                self.floating_bot.show()
        except:
            self.floating_bot.show()
    
    def show_settings(self):
        """Show settings dialog"""
        settings_window = tk.Toplevel(self.root)
        settings_window.title("STARK Settings")
        settings_window.geometry("350x250")
        settings_window.attributes("-topmost", True)
        settings_window.configure(bg="#ecf0f1")
        
        # Settings content
        title = tk.Label(settings_window, text="STARK Settings", 
                        font=("Arial", 14, "bold"), bg="#ecf0f1", fg="#2c3e50")
        title.pack(pady=10)
        
        # Bot position
        position_frame = tk.LabelFrame(settings_window, text="Bot Position", 
                                     bg="#ecf0f1", fg="#2c3e50", padx=10, pady=5)
        position_frame.pack(fill="x", padx=10, pady=5)
        
        reset_btn = tk.Button(position_frame, text="Reset Position", 
                            command=self.reset_bot_position, bg="#3498db", fg="white")
        reset_btn.pack()
        
        # System tray
        tray_frame = tk.LabelFrame(settings_window, text="System Tray", 
                                 bg="#ecf0f1", fg="#2c3e50", padx=10, pady=5)
        tray_frame.pack(fill="x", padx=10, pady=5)
        
        if TRAY_AVAILABLE:
            tk.Label(tray_frame, text="System tray is available", 
                    bg="#ecf0f1", fg="#27ae60").pack()
        else:
            tk.Label(tray_frame, text="System tray not available", 
                    bg="#ecf0f1", fg="#e74c3c").pack()
            tk.Label(tray_frame, text="Install: pip install pillow pystray", 
                    bg="#ecf0f1", fg="#7f8c8d", font=("Arial", 8)).pack()
        
        # Close button
        close_btn = tk.Button(settings_window, text="Close", 
                            command=settings_window.destroy, 
                            bg="#95a5a6", fg="white", padx=20)
        close_btn.pack(pady=10)
    
    def reset_bot_position(self):
        """Reset bot to default position"""
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = screen_width - 80
        y = screen_height - 160
        self.floating_bot.root.geometry(f"60x60+{x}+{y}")
    
    def run(self):
        """Run the main application loop"""
        logger.info("Starting STARK GUI Application")
        
        print("STARK GUI System Starting...")
        print("- Floating bot widget active")
        print("- Click the bot to open chat interface")
        print("- Right-click system tray for options" if TRAY_AVAILABLE else "- System tray not available")
        print("- Press Ctrl+C to quit")
        
        try:
            self.root.mainloop()
        except KeyboardInterrupt:
            logger.info("Application interrupted by user")
        finally:
            self.cleanup()
    
    def cleanup(self):
        """Clean up resources"""
        logger.info("Cleaning up STARK GUI Application")
        
        self.is_running = False
        
        # Stop system tray
        if self.tray_manager:
            self.tray_manager.stop()
        
        # Shutdown STARK
        if self.stark and hasattr(self.stark, 'shutdown'):
            try:
                self.stark.shutdown()
            except Exception as e:
                logger.error(f"Error shutting down STARK: {e}")
        
        # Destroy GUI components
        try:
            self.root.quit()
        except:
            pass
    
    def quit(self):
        """Quit the application"""
        self.cleanup()
        sys.exit(0)


def main():
    """Main entry point for GUI application"""
    try:
        app = STARKGUIApp()
        app.run()
    except Exception as e:
        print(f"Error starting STARK GUI: {e}")
        print("Make sure you have installed the required dependencies:")
        print("pip install pillow pystray")
        sys.exit(1)


if __name__ == "__main__":
    main()