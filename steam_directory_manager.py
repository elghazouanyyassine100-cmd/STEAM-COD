import os
import sys
import re
import threading
import concurrent.futures
from typing import Dict, List, Optional, Callable, Any

# OS Detection
IS_WINDOWS = sys.platform.startswith("win")

if IS_WINDOWS:
    import winreg
    import ctypes
    # For filedialog fallback inside standard GUI bindings
    import tkinter as tk
    from tkinter import filedialog
else:
    winreg = None
    ctypes = None
    filedialog = None


class SteamDirectoryManager:
    """
    Advanced Directory Architecture Manager for 'Yassine steam' / 'Yassine Key'.
    Manages robust automatic scanning, manual directory overriding, browsing, 
    and path validation for manifest and asset backups.
    """

    COMMON_PATHS = [
        "Program Files/Steam",
        "Program Files (x86)/Steam",
        "Steam",
        "Games/Steam",
        "SteamLibrary",
    ]

    EXCLUDE_DIRS = {
        "windows", "system volume information", "$recycle.bin", 
        "programdata", "appdata", "microsoft", "boot", "intel", 
        "amd", "nvidia"
    }

    def __init__(self, ui_updates_callback: Optional[Callable[[str, str], None]] = None):
        """
        Initializes the Directory Manager.
        
        :param ui_updates_callback: Optional callback for status bar or log stream in the GUI.
                                    Expected signature: callback(message: str, category: str)
                                    where category can be "info", "success", "warning", "error".
        """
        self.log_callback = ui_updates_callback
        
        # State variables holding verified paths
        self.steam_root_path: str = ""
        self.steamapps_path: str = ""
        self.manifest_node_path: str = ""
        self.node_type: str = "Unassigned"  # 'depotcache', 'steamapps_fallback', or 'custom'
        self.secondary_libraries: List[str] = []

    def _log(self, message: str, category: str = "info"):
        """Thread-safe logging and UI status update trigger."""
        print(f"[{category.upper()}] {message}")
        if self.log_callback:
            try:
                self.log_callback(message, category)
            except Exception as e:
                print(f"Error executing UI logging callback: {e}")

    # =========================================================================
    # SECTION 1: SYSTEM AUTOMATIC DISCOVERY ENGINE (AUTO-SCAN)
    # =========================================================================

    def _get_fixed_drives(self) -> List[str]:
        """
        Queries logical drives and filters to return only fixed local drives (e.g. HDD/SSD).
        Excludes CD-ROMs, floppy disks, network storage, and RAM disks to avoid lag.
        """
        drives = []
        if IS_WINDOWS and ctypes:
            try:
                bitmask = ctypes.windll.kernel32.GetLogicalDrives()
                for i in range(26):
                    if bitmask & (1 << i):
                        drive_letter = f"{chr(65 + i)}:\\"
                        # DRIVE_FIXED = 3
                        if ctypes.windll.kernel32.GetDriveTypeW(drive_letter) == 3:
                            drives.append(drive_letter)
            except Exception as e:
                self._log(f"Low-level drive check failed: {e}. Falling back to broad search.", "warning")
                for letter in "CDEFGHIJKLMNOPQRSTUVWXYZ":
                    drive = f"{letter}:\\"
                    if os.path.exists(drive):
                        drives.append(drive)
        else:
            # Unix-like paths or fallbacks
            for path in ["/usr/games", "/usr/share", "/home", os.path.expanduser("~")]:
                if os.path.exists(path):
                    drives.append(path)
        return drives

    def _scan_windows_registry(self) -> Optional[str]:
        """Queries multiple registry hives instantly to locate the primary SteamPath."""
        if not IS_WINDOWS or not winreg:
            return None

        self._log("Initiating instant Windows Registry lookup...", "info")
        targets = [
            (winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath"),
            (winreg.HKEY_LOCAL_MACHINE, r"Software\Valve\Steam", "InstallPath"),
            (winreg.HKEY_LOCAL_MACHINE, r"Software\Wow6432Node\Valve\Steam", "InstallPath")
        ]

        for hive, subkey, val_name in targets:
            try:
                with winreg.OpenKey(hive, subkey, 0, winreg.KEY_READ) as key:
                    path, _ = winreg.QueryValueEx(key, val_name)
                    if path and os.path.exists(path):
                        clean_path = os.path.abspath(path.replace("/", "\\"))
                        self._log(f"Steam located in Registry: {clean_path}", "success")
                        return clean_path
            except FileNotFoundError:
                continue
            except Exception as e:
                self._log(f"Registry read warning on {subkey}: {e}", "warning")
        return None

    def _check_default_directories(self, drives: List[str]) -> Optional[str]:
        """Quickly checks standard directory paths without doing a recursive disk-walk."""
        self._log("Searching default installation paths...", "info")
        for drive in drives:
            for sub in self.COMMON_PATHS:
                test_path = os.path.join(drive, sub)
                if os.path.exists(test_path):
                    resolved = os.path.abspath(test_path)
                    self._log(f"Steam located in default path: {resolved}", "success")
                    return resolved
        return None

    def _walk_single_drive(self, drive_root: str) -> Optional[str]:
        """Traverses a single drive safely, skipping system areas with directory pruning."""
        try:
            for root, dirs, files in os.walk(drive_root, topdown=True):
                # Prune lists in-place to optimize scan speeds and avoid permissions restrictions
                dirs[:] = [
                    d for d in dirs 
                    if d.lower() not in self.EXCLUDE_DIRS and not d.startswith(".")
                ]
                for filename in files:
                    if filename.lower() == "steam.exe":
                        path_candidate = os.path.abspath(root)
                        if os.path.exists(os.path.join(path_candidate, "steamapps")):
                            return path_candidate
        except PermissionError:
            pass
        except Exception as e:
            self._log(f"Error scanning {drive_root}: {e}", "warning")
        return None

    def _deep_drive_search(self, drives: List[str]) -> Optional[str]:
        """Spins up a secure background threadpool for concurrent, optimized local drive scans."""
        self._log("Registry/Common scans yielded no path. Activating multi-threaded deep drive scan...", "warning")
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(drives)) as executor:
            futures = {executor.submit(self._walk_single_drive, drive): drive for drive in drives}
            for future in concurrent.futures.as_completed(futures):
                result = future.result()
                if result:
                    self._log(f"Deep scan successfully discovered active Steam Path: {result}", "success")
                    return result
        return None

    def _parse_secondary_libraries(self, steam_root: str) -> List[str]:
        """Extracts alternative game library directories using the Steam configuration manifest."""
        libraries = []
        vdf = os.path.join(steam_root, "steamapps", "libraryfolders.vdf")
        if not os.path.exists(vdf):
            return libraries

        try:
            with open(vdf, "r", encoding="utf-8", errors="ignore") as file:
                data = file.read()
            # Extract standard quoted paths inside VDF structure
            paths = re.findall(r'"path"\s+"([^"]+)"', data, re.IGNORECASE)
            for path in paths:
                normalized = os.path.abspath(path.replace("\\\\", "\\"))
                if os.path.exists(normalized) and normalized != os.path.abspath(steam_root):
                    libraries.append(normalized)
                    self._log(f"Detected secondary storage library: {normalized}", "success")
        except Exception as e:
            self._log(f"Could not parse library VDF: {e}", "warning")
        return libraries

    def run_auto_scan(self) -> Dict[str, Any]:
        """
        Orchestrates auto-discovery. Sequentially tries:
          1. Windows Registry (Sub-millisecond)
          2. Standard installation paths (Sub-millisecond)
          3. Multi-threaded Deep Drive Scan (Optimized traversal)
          
        Once located, automatically configures steamapps & fallback manifest nodes.
        """
        self._log("Auto-scan initiated across all fixed storage devices...", "info")
        
        # Step 1: Query Registry
        steam_path = self._scan_windows_registry()
        
        # Step 2: Query Default Paths
        drives = self._get_fixed_drives()
        if not steam_path:
            steam_path = self._check_default_directories(drives)
            
        # Step 3: Deep Scan fallback
        if not steam_path:
            steam_path = self._deep_drive_search(drives)

        if steam_path and os.path.exists(steam_path):
            self.steam_root_path = steam_path
            self.steamapps_path = os.path.join(steam_path, "steamapps")
            
            # Map manifest targets
            depotcache = os.path.join(self.steamapps_path, "depotcache")
            if os.path.exists(depotcache):
                self.manifest_node_path = depotcache
                self.node_type = "depotcache"
            else:
                self.manifest_node_path = self.steamapps_path
                self.node_type = "steamapps_fallback"
                self._log("Sub-directory 'depotcache' absent. Defaulting manifest target node to 'steamapps'.", "info")
                
            self.secondary_libraries = self._parse_secondary_libraries(steam_path)
            
            self._log("Directory architecture mapped successfully!", "success")
            return self.get_summary()
        else:
            self._log("Automatic Steam path detection failed. Manual input required.", "error")
            return {"status": "failed", "message": "Steam was not detected on this system."}

    # =========================================================================
    # SECTION 2: MANUAL OVERRIDES, BROWSE AND VALIDATION ACTIONS
    # =========================================================================

    def manual_override_steam_root(self, folder_path: str) -> bool:
        """
        Explicitly replaces the steam root path with a manual configuration,
        and recalculates the relative subsystem mapping.
        """
        if not folder_path or not os.path.exists(folder_path):
            self._log(f"Invalid Root Path Manual Override: Folder does not exist: {folder_path}", "error")
            return False

        self.steam_root_path = os.path.abspath(folder_path)
        self.steamapps_path = os.path.join(self.steam_root_path, "steamapps")
        
        depotcache = os.path.join(self.steamapps_path, "depotcache")
        if os.path.exists(depotcache):
            self.manifest_node_path = depotcache
            self.node_type = "depotcache"
        else:
            self.manifest_node_path = self.steamapps_path
            self.node_type = "steamapps_fallback"
            
        self.secondary_libraries = self._parse_secondary_libraries(self.steam_root_path)
        self._log(f"Manual override established. Path linked: {self.steam_root_path}", "success")
        return True

    def manual_override_manifest_node(self, folder_path: str) -> bool:
        """Explicitly sets a custom manifest target node bypassed from standard steam mappings."""
        if not folder_path or not os.path.exists(folder_path):
            self._log(f"Invalid Manifest Path Manual Override: Folder does not exist.", "error")
            return False
            
        self.manifest_node_path = os.path.abspath(folder_path)
        self.node_type = "custom"
        self._log(f"Custom Manifest node manual track bound: {self.manifest_node_path}", "success")
        return True

    def browse_and_update_steam_root(self, gui_entry_widget: Any = None) -> Optional[str]:
        """
        Launches standard dialog to select steam folder. If successful,
        safely overrides config and populates the GUI entry element automatically.
        """
        if not filedialog:
            self._log("File dialog capabilities not available in this runtime context.", "error")
            return None

        try:
            selected = filedialog.askdirectory(title="Locate Main Steam Root Folder")
            if selected:
                clean_selected = os.path.abspath(selected)
                success = self.manual_override_steam_root(clean_selected)
                if success and gui_entry_widget:
                    self._update_ui_widget(gui_entry_widget, clean_selected)
                return clean_selected
        except Exception as e:
            self._log(f"Failed opening folder selector dialog: {e}", "error")
        return None

    def browse_and_update_manifest_node(self, gui_entry_widget: Any = None) -> Optional[str]:
        """
        Launches folder dialog to manually locate custom manifests/depotcache node.
        """
        if not filedialog:
            self._log("File dialog capabilities not available in this runtime context.", "error")
            return None

        try:
            selected = filedialog.askdirectory(title="Select Depotcache / Manifests Folder")
            if selected:
                clean_selected = os.path.abspath(selected)
                success = self.manual_override_manifest_node(clean_selected)
                if success and gui_entry_widget:
                    self._update_ui_widget(gui_entry_widget, clean_selected)
                return clean_selected
        except Exception as e:
            self._log(f"Failed opening folder selector dialog: {e}", "error")
        return None

    def _update_ui_widget(self, widget: Any, value: str):
        """Safely injects text value to either CustomTkinter, standard Tkinter elements, or PyQt lines."""
        try:
            # Check for Tkinter/CustomTkinter clear and insert methods
            if hasattr(widget, "delete") and hasattr(widget, "insert"):
                widget.delete(0, "end")
                widget.insert(0, value)
            # Check for PyQt select style setText methods
            elif hasattr(widget, "setText"):
                widget.setText(value)
        except Exception as e:
            self._log(f"Could not automatically sync path block to GUI Widget: {e}", "warning")

    # =========================================================================
    # SECTION 3: SYSTEM SUMMARIZATION AND QUERY HOOKS
    # =========================================================================

    def get_summary(self) -> Dict[str, Any]:
        """Returns the structured layout state dictionary."""
        return {
            "status": "success" if self.steam_root_path else "unassigned",
            "steam_root": self.steam_root_path,
            "steamapps_folder": self.steamapps_path,
            "manifest_node": self.manifest_node_path,
            "node_type": self.node_type,
            "secondary_libraries": self.secondary_libraries
        }


# =========================================================================
# SECTION 4: INTEGRATION & USAGE DEMO (CustomTkinter or PyQt reference blueprints)
# =========================================================================

# The code below showcases exact patterns to build CTk (CustomTkinter) interfaces.
# Unused unless ran as standard python script wrapper.

def demo_gui_with_customtkinter():
    """
    Shows how you can quickly bind this object onto an operational UI.
    """
    try:
        import customtkinter as ctk # type: ignore
    except ImportError:
        print("\n[INFO] To experience the real UI binding demo, run: 'pip install customtkinter'")
        return

    # Instantiate Application Interface
    app = ctk.CTk()
    app.title("Yassine steam - Directory Architecture Module")
    app.geometry("620x460")

    # Create UI updates logger hook
    def append_log(msg, category):
        log_view.insert("end", f"[{category.upper()}] {msg}\n")
        log_view.see("end")

    # Instantiate our backend logic manager
    manager = SteamDirectoryManager(ui_updates_callback=append_log)

    # Frame Design
    main_frame = ctk.CTkFrame(app)
    main_frame.pack(fill="both", expand=True, pady=15, padx=15)

    header = ctk.CTkLabel(main_frame, text="DIRECTORY ARCHITECTURE CONFIGURATION", font=("Consolas", 15, "bold"))
    header.pack(pady=10)

    # Entry fields and widgets
    # Field 1: Steam Path
    f1_frame = ctk.CTkFrame(main_frame)
    f1_frame.pack(fill="x", padx=15, pady=8)
    ctk.CTkLabel(f1_frame, text="Steam Root Path:").pack(side="left", padx=10)
    steam_entry = ctk.CTkEntry(f1_frame, width=320)
    steam_entry.pack(side="left", padx=10, fill="x", expand=True)
    
    # Bind browse button to browse_and_update_steam_root passing the input widget!
    btn_browse_root = ctk.CTkButton(
        f1_frame, 
        text="Browse", 
        width=80, 
        command=lambda: manager.browse_and_update_steam_root(steam_entry)
    )
    btn_browse_root.pack(side="right", padx=10)

    # Field 2: Manifest Target Node
    f2_frame = ctk.CTkFrame(main_frame)
    f2_frame.pack(fill="x", padx=15, pady=8)
    ctk.CTkLabel(f2_frame, text="Manifest Node: ").pack(side="left", padx=10)
    manifest_entry = ctk.CTkEntry(f2_frame, width=320)
    manifest_entry.pack(side="left", padx=10, fill="x", expand=True)
    
    # Bind browse button to browse_and_update_manifest_node passing the widget!
    btn_browse_manifest = ctk.CTkButton(
        f2_frame, 
        text="Browse", 
        width=80, 
        command=lambda: manager.browse_and_update_manifest_node(manifest_entry)
    )
    btn_browse_manifest.pack(side="right", padx=10)

    # Controls row
    controls_frame = ctk.CTkFrame(main_frame)
    controls_frame.pack(fill="x", padx=15, pady=10)

    # Manual action triggers or Autoscan binder
    def trigger_background_scan():
        # Spin up logic on separate thread to prevent UI freezing/lagging
        def scan_job():
            append_log("Starting automated scan worker on separate thread...", "info")
            info = manager.run_auto_scan()
            if info["status"] == "success":
                # Ensure UI is updated safely
                manager._update_ui_widget(steam_entry, info["steam_root"])
                manager._update_ui_widget(manifest_entry, info["manifest_node"])

        threading.Thread(target=scan_job, daemon=True).start()

    btn_auto = ctk.CTkButton(
        controls_frame, 
        text="Run Auto-Scan (Registry & Drives)", 
        fg_color="#10B981", 
        hover_color="#059669",
        command=trigger_background_scan
    )
    btn_auto.pack(side="left", padx=10, pady=10, expand=True, fill="x")

    # Console / Log panel inside UI
    log_frame = ctk.CTkFrame(main_frame)
    log_frame.pack(fill="both", expand=True, padx=15, pady=10)
    
    ctk.CTkLabel(log_frame, text="LOGS & HANDSHAKE CODES:", font=("Consolas", 10)).pack(anchor="w", padx=10)
    log_view = ctk.CTkTextbox(log_frame, height=120, font=("Consolas", 11))
    log_view.pack(fill="both", expand=True, padx=5, pady=5)

    append_log("Manager active. Ready for auto-scan or manual directory mapping.", "info")
    app.mainloop()


if __name__ == "__main__":
    # If CTK is installed and windowing support exists, running directly will spawn the demo canvas!
    if len(sys.argv) > 1 and sys.argv[1] == "--gui":
        demo_gui_with_customtkinter()
    else:
        # Standard CLI demonstration of the robust class
        mgr = SteamDirectoryManager()
        summary = mgr.run_auto_scan()
        print("\nFinal Scan Output Structure ready to integrate:")
        print(summary)
        print("\nPass '--gui' flag to test physical desktop UI controls mockup!")
