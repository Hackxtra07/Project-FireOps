import tkinter as tk
from tkinter import ttk, messagebox, filedialog, scrolledtext
import subprocess
import os
import json
import configparser
import threading
import time
import psutil
from datetime import datetime
import glob
import shutil
from pathlib import Path

class MultiToolGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Python MultiTool Integration Platform")
        self.root.geometry("1400x900")
        self.root.configure(bg='#2b2b2b')
        
        # Configuration
        self.config_file = "multitool_config.json"
        self.workspace_file = "current_workspace.json"
        self.tools_file = "tools_registry.json"
        
        # Data storage
        self.tools = []
        self.workspaces = {}
        self.current_workspace = "default"
        self.running_processes = []
        self.favorites = set()
        self.recent_tools = []
        
        # Load data
        self.load_config()
        self.load_tools()
        self.load_workspace()
        
        # Setup GUI
        self.setup_gui()
        
        # Auto-scan for .desktop files on Desktop only by default
        self.auto_scan_desktop_files()
        
    def setup_gui(self):
        """Setup the main GUI interface"""
        # Create main frames
        self.setup_sidebar()
        self.setup_main_area()
        self.setup_status_bar()
        
    def setup_sidebar(self):
        """Setup the left sidebar"""
        self.sidebar = tk.Frame(self.root, bg='#1e1e1e', width=250)
        self.sidebar.pack(side=tk.LEFT, fill=tk.Y, padx=5, pady=5)
        self.sidebar.pack_propagate(False)
        
        # Workspace selector
        tk.Label(self.sidebar, text="Workspace", bg='#1e1e1e', fg='white', 
                font=('Arial', 10, 'bold')).pack(pady=(10,5), anchor='w')
        
        self.workspace_var = tk.StringVar(value=self.current_workspace)
        workspace_frame = tk.Frame(self.sidebar, bg='#1e1e1e')
        workspace_frame.pack(fill=tk.X, padx=5, pady=5)
        
        self.workspace_combo = ttk.Combobox(workspace_frame, textvariable=self.workspace_var,
                                          values=list(self.workspaces.keys()))
        self.workspace_combo.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.workspace_combo.bind('<<ComboboxSelected>>', self.change_workspace)
        
        tk.Button(workspace_frame, text="+", bg='#4CAF50', fg='white',
                 command=self.create_workspace, width=3).pack(side=tk.RIGHT, padx=(5,0))
        
        # Tool categories
        self.setup_tool_categories()
        
        # Quick actions
        self.setup_quick_actions()
        
    def setup_tool_categories(self):
        """Setup tool categories in sidebar"""
        categories_frame = tk.Frame(self.sidebar, bg='#1e1e1e')
        categories_frame.pack(fill=tk.X, pady=10)
        
        tk.Label(categories_frame, text="Categories", bg='#1e1e1e', fg='white',
                font=('Arial', 10, 'bold')).pack(anchor='w')
        
        categories = ["All Tools", "Favorites", "Recent", "Development", 
                     "Design", "Utilities", "Automation", "Custom"]
        
        self.category_var = tk.StringVar(value="All Tools")
        for category in categories:
            rb = tk.Radiobutton(categories_frame, text=category, variable=self.category_var,
                               value=category, command=self.filter_tools,
                               bg='#1e1e1e', fg='white', selectcolor='#2b2b2b')
            rb.pack(anchor='w', pady=2)
    
    def setup_quick_actions(self):
        """Setup quick action buttons"""
        actions_frame = tk.Frame(self.sidebar, bg='#1e1e1e')
        actions_frame.pack(fill=tk.X, side=tk.BOTTOM, pady=10)
        
        tk.Label(actions_frame, text="Quick Actions", bg='#1e1e1e', fg='white',
                font=('Arial', 10, 'bold')).pack(anchor='w')
        
        action_buttons = [
            ("Scan Tools", self.ask_scan_location),
            ("Add Tool", self.add_custom_tool),
            ("Create Tool", self.open_tool_creator),
            ("Settings", self.open_settings),
            ("Run Batch", self.open_batch_processor)
        ]
        
        for text, command in action_buttons:
            btn = tk.Button(actions_frame, text=text, command=command,
                          bg='#555', fg='white', relief='flat')
            btn.pack(fill=tk.X, pady=2)
    
    def setup_main_area(self):
        """Setup the main content area"""
        main_frame = tk.Frame(self.root, bg='#2b2b2b')
        main_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Search and filter
        self.setup_search_filter(main_frame)
        
        # Tool display area
        self.setup_tool_display(main_frame)
        
        # Process monitor
        self.setup_process_monitor(main_frame)
    
    def setup_search_filter(self, parent):
        """Setup search and filter controls"""
        search_frame = tk.Frame(parent, bg='#2b2b2b')
        search_frame.pack(fill=tk.X, pady=5)
        
        tk.Label(search_frame, text="Search:", bg='#2b2b2b', fg='white').pack(side=tk.LEFT)
        
        self.search_var = tk.StringVar()
        self.search_entry = tk.Entry(search_frame, textvariable=self.search_var, width=30)
        self.search_entry.pack(side=tk.LEFT, padx=5)
        self.search_entry.bind('<KeyRelease>', self.filter_tools)
        
        tk.Button(search_frame, text="Clear", command=self.clear_search,
                 bg='#555', fg='white').pack(side=tk.LEFT, padx=5)
    
    def setup_tool_display(self, parent):
        """Setup the main tool display area"""
        # Create notebook for different views
        self.main_notebook = ttk.Notebook(parent)
        self.main_notebook.pack(fill=tk.BOTH, expand=True)
        
        # Grid view tab
        self.grid_frame = tk.Frame(self.main_notebook, bg='#2b2b2b')
        self.main_notebook.add(self.grid_frame, text="Grid View")
        
        # List view tab
        self.list_frame = tk.Frame(self.main_notebook, bg='#2b2b2b')
        self.main_notebook.add(self.list_frame, text="List View")
        
        # Setup tool containers
        self.setup_grid_view()
        self.setup_list_view()
    
    def setup_grid_view(self):
        """Setup grid view for tools"""
        self.grid_canvas = tk.Canvas(self.grid_frame, bg='#2b2b2b')
        self.grid_scrollbar = ttk.Scrollbar(self.grid_frame, orient="vertical", 
                                          command=self.grid_canvas.yview)
        self.grid_scrollable_frame = tk.Frame(self.grid_canvas, bg='#2b2b2b')
        
        self.grid_scrollable_frame.bind(
            "<Configure>",
            lambda e: self.grid_canvas.configure(scrollregion=self.grid_canvas.bbox("all"))
        )
        
        self.grid_canvas.create_window((0, 0), window=self.grid_scrollable_frame, anchor="nw")
        self.grid_canvas.configure(yscrollcommand=self.grid_scrollbar.set)
        
        self.grid_canvas.pack(side="left", fill="both", expand=True)
        self.grid_scrollbar.pack(side="right", fill="y")
        
        # Bind mouse wheel
        self.grid_canvas.bind("<MouseWheel>", self.on_mousewheel)
    
    def setup_list_view(self):
        """Setup list view for tools"""
        columns = ("Favorite", "Name", "Category", "Type", "Last Used")
        self.tool_tree = ttk.Treeview(self.list_frame, columns=columns, show="headings")
        
        # Configure columns
        self.tool_tree.heading("Favorite", text="★")
        self.tool_tree.heading("Name", text="Tool Name")
        self.tool_tree.heading("Category", text="Category")
        self.tool_tree.heading("Type", text="Type")
        self.tool_tree.heading("Last Used", text="Last Used")
        
        self.tool_tree.column("Favorite", width=30)
        self.tool_tree.column("Name", width=200)
        self.tool_tree.column("Category", width=100)
        self.tool_tree.column("Type", width=100)
        self.tool_tree.column("Last Used", width=100)
        
        # Scrollbar
        tree_scroll = ttk.Scrollbar(self.list_frame, orient="vertical", 
                                  command=self.tool_tree.yview)
        self.tool_tree.configure(yscrollcommand=tree_scroll.set)
        
        self.tool_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tree_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Bind double-click
        self.tool_tree.bind("<Double-1>", self.launch_from_list)
    
    def setup_process_monitor(self, parent):
        """Setup process monitoring area"""
        monitor_frame = tk.LabelFrame(parent, text="Running Processes", 
                                    bg='#2b2b2b', fg='white')
        monitor_frame.pack(fill=tk.X, pady=5)
        
        self.process_listbox = tk.Listbox(monitor_frame, height=4, bg='#1e1e1e', fg='white')
        self.process_listbox.pack(fill=tk.X, padx=5, pady=5)
        
        button_frame = tk.Frame(monitor_frame, bg='#2b2b2b')
        button_frame.pack(fill=tk.X, padx=5, pady=5)
        
        tk.Button(button_frame, text="Refresh", command=self.update_process_monitor,
                 bg='#555', fg='white').pack(side=tk.LEFT)
        tk.Button(button_frame, text="Stop Process", command=self.stop_selected_process,
                 bg='#d32f2f', fg='white').pack(side=tk.LEFT, padx=5)
    
    def setup_status_bar(self):
        """Setup the status bar"""
        self.status_frame = tk.Frame(self.root, bg='#1e1e1e', height=20)
        self.status_frame.pack(side=tk.BOTTOM, fill=tk.X)
        self.status_frame.pack_propagate(False)
        
        self.status_label = tk.Label(self.status_frame, text="Ready", 
                                   bg='#1e1e1e', fg='white', anchor='w')
        self.status_label.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        
        self.stats_label = tk.Label(self.status_frame, text="Tools: 0 | Running: 0", 
                                  bg='#1e1e1e', fg='white', anchor='e')
        self.stats_label.pack(side=tk.RIGHT, padx=5)
    
    def auto_scan_desktop_files(self):
        """Auto-scan only Desktop folder by default"""
        desktop_path = os.path.expanduser("~/Desktop")
        if os.path.exists(desktop_path):
            new_tools = self.scan_location(desktop_path)
            if new_tools:
                self.update_status(f"Auto-scanned Desktop: found {len(new_tools)} tools")
            else:
                self.update_status("Auto-scanned Desktop: no tools found")
        self.filter_tools()
    
    def ask_scan_location(self):
        """Ask user where to scan for tools"""
        dialog = ScanLocationDialog(self.root)
        if dialog.result:
            locations = dialog.result
            total_new_tools = 0
            
            for location in locations:
                if location == "desktop":
                    path = os.path.expanduser("~/Desktop")
                elif location == "applications":
                    path = os.path.expanduser("~/.local/share/applications")
                elif location == "system_applications":
                    path = "/usr/share/applications"
                elif location == "custom":
                    path = filedialog.askdirectory(title="Select custom directory to scan")
                    if not path:
                        continue
                
                if os.path.exists(path):
                    new_tools = self.scan_location(path)
                    total_new_tools += len(new_tools)
                    self.update_status(f"Scanned {path}: found {len(new_tools)} tools")
            
            self.save_tools()
            self.filter_tools()
            messagebox.showinfo("Scan Complete", f"Found {total_new_tools} new tools")
    
    def scan_location(self, location_path):
        """Scan a specific location for .desktop files"""
        new_tools = []
        
        if os.path.exists(location_path):
            for file in glob.glob(os.path.join(location_path, "*.desktop")):
                tool_info = self.parse_desktop_file(file)
                if tool_info and self.is_python_tool(tool_info):
                    # Check if tool already exists
                    if not any(t['exec'] == tool_info['exec'] and t['desktop_file'] == tool_info['desktop_file'] for t in self.tools):
                        new_tools.append(tool_info)
                        self.tools.append(tool_info)
        
        return new_tools
    
    def parse_desktop_file(self, file_path):
        """Parse .desktop file and extract tool information with error handling"""
        try:
            # Read file content manually to handle encoding issues
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            # Create a new config parser
            config = configparser.ConfigParser(strict=False)
            
            # Handle duplicate options by allowing them
            config.optionxform = lambda option: option  # Preserve case
            
            try:
                config.read_string(content)
            except configparser.DuplicateOptionError as e:
                # Handle duplicate options by reading line by line
                self.fix_duplicate_options(file_path, config)
            except configparser.MissingSectionHeaderError:
                # Add default section header if missing
                content = '[Desktop Entry]\n' + content
                config.read_string(content)
            
            if 'Desktop Entry' in config:
                entry = config['Desktop Entry']
                tool_info = {
                    'name': entry.get('Name', os.path.basename(file_path).replace('.desktop', '')),
                    'exec': self.clean_exec_command(entry.get('Exec', '')),
                    'icon': entry.get('Icon', ''),
                    'comment': entry.get('Comment', ''),
                    'categories': entry.get('Categories', '').split(';'),
                    'type': entry.get('Type', 'Application'),
                    'desktop_file': file_path,
                    'last_used': None,
                    'use_count': 0,
                    'favorite': False,
                    'terminal': entry.get('Terminal', 'false').lower() == 'true',
                    'path': entry.get('Path', '')
                }
                return tool_info
        except Exception as e:
            print(f"Error parsing {file_path}: {e}")
        return None
    
    def fix_duplicate_options(self, file_path, config):
        """Handle duplicate options in .desktop files"""
        try:
            # Read file and remove duplicates manually
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                lines = f.readlines()
            
            # Remove duplicate sections and options
            seen_sections = set()
            seen_options = set()
            clean_lines = []
            
            current_section = None
            for line in lines:
                line = line.strip()
                if line.startswith('[') and line.endswith(']'):
                    current_section = line
                    if current_section not in seen_sections:
                        seen_sections.add(current_section)
                        clean_lines.append(line)
                    else:
                        current_section = None
                elif current_section and '=' in line:
                    option = line.split('=')[0].strip()
                    full_option = f"{current_section}.{option}"
                    if full_option not in seen_options:
                        seen_options.add(full_option)
                        clean_lines.append(line)
                else:
                    clean_lines.append(line)
            
            # Parse cleaned content
            config.read_string('\n'.join(clean_lines))
        except Exception as e:
            print(f"Error fixing duplicates in {file_path}: {e}")
    
    def clean_exec_command(self, exec_cmd):
        """Clean execution command by removing desktop file parameters"""
        if not exec_cmd:
            return ""
        
        # Remove common desktop file parameters
        clean_cmd = exec_cmd
        parameters_to_remove = ['%f', '%F', '%u', '%U', '%i', '%c', '%k']
        
        for param in parameters_to_remove:
            clean_cmd = clean_cmd.replace(param, '')
        
        # Remove leading/trailing whitespace and clean up
        clean_cmd = clean_cmd.strip()
        
        # Remove any resulting double spaces
        while '  ' in clean_cmd:
            clean_cmd = clean_cmd.replace('  ', ' ')
        
        return clean_cmd
    
    def is_python_tool(self, tool_info):
        """Check if the tool is a Python application or custom tool"""
        exec_cmd = tool_info['exec'].lower()
        
        # Consider it a Python tool if:
        # 1. It contains python/py commands
        # 2. It's a .py file
        # 3. It's a custom tool
        # 4. It's from desktop (we'll be more inclusive for desktop files)
        if tool_info.get('desktop_file', ''):
            desktop_dir = os.path.dirname(tool_info['desktop_file'])
            if 'Desktop' in desktop_dir:
                # Be more inclusive for desktop files - accept all
                return True
        
        return any(keyword in exec_cmd for keyword in ['python', 'py', '.py']) or tool_info.get('custom', False)
    
    def launch_tool(self, tool):
        """Launch a tool using multiple methods"""
        try:
            # Update tool usage stats
            tool['last_used'] = datetime.now().isoformat()
            tool['use_count'] = tool.get('use_count', 0) + 1
            
            # Add to recent tools
            if tool in self.recent_tools:
                self.recent_tools.remove(tool)
            self.recent_tools.append(tool)
            if len(self.recent_tools) > 10:
                self.recent_tools.pop(0)
            
            # Try different launch methods
            success = False
            process = None
            
            # Method 1: Direct command execution (most reliable)
            if tool['exec']:
                exec_cmd = tool['exec']
                
                # Handle working directory
                working_dir = None
                if tool.get('path'):
                    working_dir = tool['path']
                
                # Handle terminal applications
                if tool.get('terminal', False):
                    # Launch in terminal
                    terminal_cmd = self.get_terminal_command(exec_cmd, working_dir)
                    process = subprocess.Popen(terminal_cmd, shell=True)
                else:
                    # Launch directly
                    if working_dir:
                        process = subprocess.Popen(exec_cmd, shell=True, cwd=working_dir)
                    else:
                        process = subprocess.Popen(exec_cmd, shell=True)
                
                success = True
            
            # Method 2: gtk-launch (only for standard application directories)
            if not success and tool.get('desktop_file'):
                desktop_file = tool['desktop_file']
                app_name = os.path.basename(desktop_file).replace('.desktop', '')
                
                # Check if it's in a standard applications directory
                standard_dirs = [
                    os.path.expanduser("~/.local/share/applications"),
                    "/usr/share/applications",
                    "/usr/local/share/applications"
                ]
                
                if any(desktop_file.startswith(dir_path) for dir_path in standard_dirs):
                    try:
                        process = subprocess.Popen(['gtk-launch', app_name])
                        success = True
                    except Exception as e:
                        print(f"gtk-launch failed: {e}")
            
            # Method 3: xdg-open as fallback
            if not success and tool.get('desktop_file'):
                try:
                    process = subprocess.Popen(['xdg-open', tool['desktop_file']])
                    success = True
                except Exception as e:
                    print(f"xdg-open failed: {e}")
            
            if not success:
                raise Exception("All launch methods failed")
            
            # Track process
            process_info = {
                'process': process,
                'tool_name': tool['name'],
                'start_time': datetime.now(),
                'pid': process.pid
            }
            self.running_processes.append(process_info)
            
            self.update_process_monitor()
            self.update_status(f"Launched: {tool['name']}")
            self.save_tools()
            
        except Exception as e:
            messagebox.showerror("Launch Error", 
                               f"Failed to launch {tool['name']}:\n{str(e)}\n\n"
                               f"Command: {tool.get('exec', 'N/A')}\n"
                               f"File: {tool.get('desktop_file', 'N/A')}")
    
    def get_terminal_command(self, exec_cmd, working_dir=None):
        """Get terminal command for running terminal applications"""
        # Try different terminals
        terminals = [
            ['gnome-terminal', '--'],
            ['konsole', '-e'],
            ['xterm', '-e'],
            ['xfce4-terminal', '-x'],
            ['lxterminal', '-e'],
            ['mate-terminal', '--']
        ]
        
        for terminal in terminals:
            if shutil.which(terminal[0]):
                cmd = terminal + [exec_cmd]
                return ' '.join(cmd)
        
        # Fallback to generic terminal
        return f"x-terminal-emulator -e {exec_cmd}"
    
    def filter_tools(self):
        """Filter tools based on category and search"""
        category = self.category_var.get()
        search_term = self.search_var.get().lower()
        
        filtered_tools = []
        for tool in self.tools:
            # Category filter
            if category == "Favorites" and not tool.get('favorite', False):
                continue
            elif category == "Recent" and tool not in self.recent_tools[-10:]:
                continue
            elif category not in ["All Tools", "Favorites", "Recent"]:
                if category.lower() not in [c.lower() for c in tool.get('categories', [])]:
                    continue
            
            # Search filter
            if search_term:
                if (search_term not in tool['name'].lower() and 
                    search_term not in tool.get('comment', '').lower()):
                    continue
            
            filtered_tools.append(tool)
        
        self.display_tools_grid(filtered_tools)
        self.display_tools_list(filtered_tools)
        self.update_stats()
    
    def display_tools_grid(self, tools):
        """Display tools in grid view"""
        # Clear existing widgets
        for widget in self.grid_scrollable_frame.winfo_children():
            widget.destroy()
        
        # Create tool buttons
        row, col = 0, 0
        max_cols = 4
        
        for tool in tools:
            self.create_tool_button(tool, row, col)
            col += 1
            if col >= max_cols:
                col = 0
                row += 1
    
    def create_tool_button(self, tool, row, col):
        """Create a tool button for grid view"""
        button_frame = tk.Frame(self.grid_scrollable_frame, bg='#3c3c3c', 
                               relief='raised', bd=1)
        button_frame.grid(row=row, column=col, padx=5, pady=5, sticky='nsew')
        
        # Favorite star
        fav_label = tk.Label(button_frame, text="★" if tool.get('favorite') else "☆",
                           bg='#3c3c3c', fg='gold' if tool.get('favorite') else 'gray',
                           font=('Arial', 12))
        fav_label.pack(anchor='ne', padx=5, pady=2)
        fav_label.bind("<Button-1>", lambda e: self.toggle_favorite(tool))
        
        # Tool icon/name
        icon_text = tool['name'][:2].upper() if not tool.get('icon') else "IC"
        icon_label = tk.Label(button_frame, text=icon_text, bg='#555', fg='white',
                            font=('Arial', 16), width=4, height=2)
        icon_label.pack(pady=5)
        
        # Tool name
        name_label = tk.Label(button_frame, text=tool['name'], bg='#3c3c3c', fg='white',
                            font=('Arial', 10, 'bold'))
        name_label.pack(pady=2)
        
        # Tool description
        if tool.get('comment'):
            desc_label = tk.Label(button_frame, text=tool['comment'], bg='#3c3c3c', 
                                fg='lightgray', font=('Arial', 8), wraplength=150)
            desc_label.pack(pady=2)
        
        # Launch button
        launch_btn = tk.Button(button_frame, text="Launch", 
                              command=lambda t=tool: self.launch_tool(t),
                              bg='#4CAF50', fg='white')
        launch_btn.pack(pady=5, fill=tk.X, padx=10)
        
        # Bind double-click to launch
        button_frame.bind("<Double-1>", lambda e, t=tool: self.launch_tool(t))
    
    def display_tools_list(self, tools):
        """Display tools in list view"""
        # Clear existing items
        for item in self.tool_tree.get_children():
            self.tool_tree.delete(item)
        
        # Add tools to list
        for tool in tools:
            fav_symbol = "★" if tool.get('favorite') else ""
            last_used = tool.get('last_used', 'Never')
            if last_used != 'Never':
                try:
                    last_used_dt = datetime.fromisoformat(last_used)
                    last_used = last_used_dt.strftime("%Y-%m-%d %H:%M")
                except:
                    pass
                    
            self.tool_tree.insert("", "end", values=(
                fav_symbol, tool['name'], 
                ', '.join(tool.get('categories', [])),
                tool.get('type', 'Application'),
                last_used
            ), tags=(tool['name'],))
    
    def launch_from_list(self, event):
        """Launch tool from list view double-click"""
        selection = self.tool_tree.selection()
        if selection:
            item = selection[0]
            tool_name = self.tool_tree.item(item, "tags")[0]
            
            for tool in self.tools:
                if tool['name'] == tool_name:
                    self.launch_tool(tool)
                    break
    
    def toggle_favorite(self, tool):
        """Toggle favorite status for a tool"""
        tool['favorite'] = not tool.get('favorite', False)
        if tool['favorite']:
            self.favorites.add(tool['name'])
        else:
            self.favorites.discard(tool['name'])
        
        self.save_tools()
        self.filter_tools()
    
    def update_process_monitor(self):
        """Update the process monitor display"""
        self.process_listbox.delete(0, tk.END)
        
        # Check running processes
        still_running = []
        for proc_info in self.running_processes:
            if proc_info['process'].poll() is None:  # Still running
                still_running.append(proc_info)
                runtime = datetime.now() - proc_info['start_time']
                self.process_listbox.insert(
                    tk.END, 
                    f"{proc_info['tool_name']} (PID: {proc_info['pid']}) - {runtime.seconds}s"
                )
            else:
                # Process finished
                self.update_status(f"Finished: {proc_info['tool_name']}")
        
        self.running_processes = still_running
        self.update_stats()
    
    def stop_selected_process(self):
        """Stop the selected process"""
        selection = self.process_listbox.curselection()
        if selection:
            index = selection[0]
            if index < len(self.running_processes):
                proc_info = self.running_processes[index]
                try:
                    proc_info['process'].terminate()
                    self.update_status(f"Stopped: {proc_info['tool_name']}")
                    self.update_process_monitor()
                except Exception as e:
                    messagebox.showerror("Error", f"Failed to stop process: {e}")
    
    def create_workspace(self):
        """Create a new workspace"""
        name = tk.simpledialog.askstring("New Workspace", "Enter workspace name:")
        if name and name not in self.workspaces:
            self.workspaces[name] = {
                'tools': [],
                'created': datetime.now().isoformat(),
                'description': ''
            }
            self.workspace_combo['values'] = list(self.workspaces.keys())
            self.workspace_var.set(name)
            self.change_workspace()
    
    def change_workspace(self):
        """Change current workspace"""
        self.current_workspace = self.workspace_var.get()
        self.load_workspace()
        self.filter_tools()
    
    def add_custom_tool(self):
        """Add a custom tool manually"""
        self.open_tool_dialog()
    
    def open_tool_dialog(self):
        """Open dialog to add custom tool"""
        creator = ToolCreator(self.root)
        if creator.result:
            self.tools.append(creator.result)
            self.save_tools()
            self.filter_tools()
    
    def open_tool_creator(self):
        """Open the tool creator dialog"""
        self.open_tool_dialog()
    
    def open_settings(self):
        """Open settings dialog"""
        SettingsDialog(self.root, self)
    
    def open_batch_processor(self):
        """Open batch processor"""
        BatchProcessor(self.root, self)
    
    def on_mousewheel(self, event):
        """Handle mouse wheel scrolling"""
        self.grid_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
    
    def clear_search(self):
        """Clear search filter"""
        self.search_var.set("")
        self.filter_tools()
    
    def update_status(self, message):
        """Update status bar"""
        self.status_label.config(text=message)
        self.root.update_idletasks()
    
    def update_stats(self):
        """Update statistics display"""
        total_tools = len(self.tools)
        running_tools = len(self.running_processes)
        self.stats_label.config(text=f"Tools: {total_tools} | Running: {running_tools}")
    
    # Data persistence methods
    def load_config(self):
        """Load configuration"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    self.workspaces = config.get('workspaces', {'default': {'tools': []}})
                    self.favorites = set(config.get('favorites', []))
        except Exception as e:
            print(f"Error loading config: {e}")
    
    def save_config(self):
        """Save configuration"""
        try:
            config = {
                'workspaces': self.workspaces,
                'favorites': list(self.favorites),
                'last_workspace': self.current_workspace
            }
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=2)
        except Exception as e:
            print(f"Error saving config: {e}")
    
    def load_tools(self):
        """Load tools registry"""
        try:
            if os.path.exists(self.tools_file):
                with open(self.tools_file, 'r') as f:
                    self.tools = json.load(f)
        except Exception as e:
            print(f"Error loading tools: {e}")
    
    def save_tools(self):
        """Save tools registry"""
        try:
            with open(self.tools_file, 'w') as f:
                json.dump(self.tools, f, indent=2)
        except Exception as e:
            print(f"Error saving tools: {e}")
    
    def load_workspace(self):
        """Load current workspace"""
        try:
            if os.path.exists(self.workspace_file):
                with open(self.workspace_file, 'r') as f:
                    workspace_data = json.load(f)
                    if self.current_workspace in workspace_data:
                        self.workspaces[self.current_workspace] = workspace_data[self.current_workspace]
        except Exception as e:
            print(f"Error loading workspace: {e}")
    
    def save_workspace(self):
        """Save current workspace"""
        try:
            workspace_data = {self.current_workspace: self.workspaces.get(self.current_workspace, {})}
            with open(self.workspace_file, 'w') as f:
                json.dump(workspace_data, f, indent=2)
        except Exception as e:
            print(f"Error saving workspace: {e}")
    
    def on_closing(self):
        """Handle application closing"""
        self.save_config()
        self.save_tools()
        self.save_workspace()
        
        # Terminate any running processes
        for proc_info in self.running_processes:
            try:
                proc_info['process'].terminate()
            except:
                pass
        
        self.root.destroy()

class ScanLocationDialog:
    """Dialog for selecting scan locations"""
    def __init__(self, parent):
        self.parent = parent
        self.result = None
        self.create_dialog()
    
    def create_dialog(self):
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("Select Scan Locations")
        self.dialog.geometry("400x300")
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        
        self.setup_checkboxes()
        self.dialog.wait_window()
    
    def setup_checkboxes(self):
        main_frame = tk.Frame(self.dialog)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        tk.Label(main_frame, text="Where would you like to scan for tools?",
                font=('Arial', 12, 'bold')).pack(anchor='w', pady=10)
        
        # Scan location options
        self.locations = {
            "desktop": tk.BooleanVar(value=True),  # Desktop enabled by default
            "applications": tk.BooleanVar(value=False),
            "system_applications": tk.BooleanVar(value=False),
            "custom": tk.BooleanVar(value=False)
        }
        
        locations_text = {
            "desktop": "Desktop folder (~/Desktop)",
            "applications": "User applications (~/.local/share/applications)",
            "system_applications": "System applications (/usr/share/applications)",
            "custom": "Custom directory (select manually)"
        }
        
        for location, var in self.locations.items():
            cb = tk.Checkbutton(main_frame, text=locations_text[location],
                              variable=var, anchor='w')
            cb.pack(fill='x', pady=5)
        
        # Buttons
        button_frame = tk.Frame(main_frame)
        button_frame.pack(fill='x', pady=20)
        
        tk.Button(button_frame, text="Scan", command=self.scan,
                 bg='#4CAF50', fg='white').pack(side=tk.RIGHT, padx=5)
        tk.Button(button_frame, text="Cancel", command=self.dialog.destroy,
                 bg='#f44336', fg='white').pack(side=tk.RIGHT, padx=5)
    
    def scan(self):
        """Get selected scan locations"""
        self.result = [loc for loc, var in self.locations.items() if var.get()]
        if not self.result:
            messagebox.showwarning("Warning", "Please select at least one location to scan")
            return
        self.dialog.destroy()

class ToolCreator:
    """Dialog for creating new tools"""
    def __init__(self, parent):
        self.parent = parent
        self.result = None
        self.create_dialog()
    
    def create_dialog(self):
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("Create New Tool")
        self.dialog.geometry("500x400")
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        
        self.setup_form()
        self.dialog.wait_window()
    
    def setup_form(self):
        form_frame = tk.Frame(self.dialog)
        form_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Tool name
        tk.Label(form_frame, text="Tool Name:").grid(row=0, column=0, sticky='w', pady=5)
        self.name_var = tk.StringVar()
        tk.Entry(form_frame, textvariable=self.name_var, width=40).grid(row=0, column=1, pady=5)
        
        # Command
        tk.Label(form_frame, text="Command:").grid(row=1, column=0, sticky='w', pady=5)
        self.cmd_var = tk.StringVar()
        cmd_frame = tk.Frame(form_frame)
        cmd_frame.grid(row=1, column=1, sticky='ew', pady=5)
        tk.Entry(cmd_frame, textvariable=self.cmd_var, width=30).pack(side=tk.LEFT)
        tk.Button(cmd_frame, text="Browse", command=self.browse_command).pack(side=tk.LEFT, padx=5)
        
        # Description
        tk.Label(form_frame, text="Description:").grid(row=2, column=0, sticky='nw', pady=5)
        self.desc_text = scrolledtext.ScrolledText(form_frame, width=40, height=4)
        self.desc_text.grid(row=2, column=1, pady=5)
        
        # Categories
        tk.Label(form_frame, text="Categories:").grid(row=3, column=0, sticky='w', pady=5)
        self.cat_var = tk.StringVar()
        tk.Entry(form_frame, textvariable=self.cat_var, width=40).grid(row=3, column=1, pady=5)
        
        # Buttons
        button_frame = tk.Frame(form_frame)
        button_frame.grid(row=4, column=0, columnspan=2, pady=10)
        
        tk.Button(button_frame, text="Create", command=self.create_tool, 
                 bg='#4CAF50', fg='white').pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="Cancel", command=self.dialog.destroy,
                 bg='#f44336', fg='white').pack(side=tk.LEFT, padx=5)
    
    def browse_command(self):
        filename = filedialog.askopenfilename(
            title="Select executable or script",
            filetypes=[("All files", "*"), ("Python files", "*.py"), ("Executable", "*.exe")]
        )
        if filename:
            self.cmd_var.set(filename)
    
    def create_tool(self):
        name = self.name_var.get().strip()
        cmd = self.cmd_var.get().strip()
        
        if not name or not cmd:
            messagebox.showerror("Error", "Name and command are required")
            return
        
        self.result = {
            'name': name,
            'exec': cmd,
            'comment': self.desc_text.get(1.0, tk.END).strip(),
            'categories': [cat.strip() for cat in self.cat_var.get().split(',')],
            'type': 'Custom',
            'custom': True,
            'last_used': None,
            'use_count': 0,
            'favorite': False
        }
        
        self.dialog.destroy()

class SettingsDialog:
    """Settings dialog"""
    def __init__(self, parent, multitool):
        self.parent = parent
        self.multitool = multitool
        self.create_dialog()
    
    def create_dialog(self):
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("Settings")
        self.dialog.geometry("400x300")
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        
        self.setup_settings()
    
    def setup_settings(self):
        notebook = ttk.Notebook(self.dialog)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # General tab
        general_frame = ttk.Frame(notebook)
        notebook.add(general_frame, text="General")
        
        # Auto-scan
        self.auto_scan_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(general_frame, text="Auto-scan for tools on startup",
                       variable=self.auto_scan_var).pack(anchor='w', pady=5)
        
        # Startup workspace
        ttk.Label(general_frame, text="Startup workspace:").pack(anchor='w', pady=5)
        self.startup_workspace = ttk.Combobox(general_frame, 
                                            values=list(self.multitool.workspaces.keys()))
        self.startup_workspace.set(self.multitool.current_workspace)
        self.startup_workspace.pack(fill=tk.X, pady=5)
        
        # Buttons
        button_frame = ttk.Frame(self.dialog)
        button_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(button_frame, text="Save", command=self.save_settings).pack(side=tk.RIGHT, padx=5)
        ttk.Button(button_frame, text="Cancel", command=self.dialog.destroy).pack(side=tk.RIGHT)
    
    def save_settings(self):
        # Save settings logic here
        self.dialog.destroy()

class BatchProcessor:
    """Batch process multiple tools"""
    def __init__(self, parent, multitool):
        self.parent = parent
        self.multitool = multitool
        self.create_dialog()
    
    def create_dialog(self):
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("Batch Processor")
        self.dialog.geometry("600x400")
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        
        self.setup_interface()
    
    def setup_interface(self):
        main_frame = ttk.Frame(self.dialog)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Available tools list
        ttk.Label(main_frame, text="Available Tools:").pack(anchor='w')
        self.available_listbox = tk.Listbox(main_frame, selectmode=tk.MULTIPLE, height=10)
        self.available_listbox.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # Populate list
        for tool in self.multitool.tools:
            self.available_listbox.insert(tk.END, tool['name'])
        
        # Control buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=10)
        
        ttk.Button(button_frame, text="Run Selected", 
                  command=self.run_batch).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Cancel", 
                  command=self.dialog.destroy).pack(side=tk.RIGHT, padx=5)
    
    def run_batch(self):
        selections = self.available_listbox.curselection()
        if not selections:
            messagebox.showwarning("Warning", "No tools selected")
            return
        
        selected_tools = []
        for index in selections:
            tool_name = self.available_listbox.get(index)
            for tool in self.multitool.tools:
                if tool['name'] == tool_name:
                    selected_tools.append(tool)
                    break
        
        # Run tools sequentially
        for tool in selected_tools:
            self.multitool.launch_tool(tool)
            # Add delay between launches if needed
            time.sleep(1)
        
        self.dialog.destroy()

def main():
    root = tk.Tk()
    app = MultiToolGUI(root)
    
    # Handle window closing
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    
    root.mainloop()

if __name__ == "__main__":
    main()
