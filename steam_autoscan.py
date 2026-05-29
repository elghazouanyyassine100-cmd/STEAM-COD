import os
import sys
import re
import queue
import threading
from typing import Dict, List, Optional, Set
import concurrent.futures

# Target OS checks
IS_WINDOWS = sys.platform.startswith("win")

if IS_WINDOWS:
    import winreg
    import ctypes
else:
    winreg = None
    ctypes = None


class SteamScanner:
    """
    A robust, fast, and production-ready scanner to locate the Steam installation
    and map the exact environment directories including 'steamapps', 'depotcache',
    and any secondary custom library locations.
    """

    COMMON_STEAM_SUBPATHS = [
        "Program Files/Steam",
        "Program Files (x86)/Steam",
        "Steam",
        "Games/Steam",
        "SteamLibrary",
    ]

    EXCLUDE_DIRS = {
        "windows",
        "system volume information",
        "$recycle.bin",
        "programdata",
        "appdata",
        "microsoft",
        "boot",
        "intel",
        "amd",
        "nvidia",
        "documents and settings",
    }

    def __init__(self, status_callback=None):
        """
        :param status_callback: Optional GUI update callback function. 
                               Receives a string message and category.
        """
        self.status_callback = status_callback
        self.found_libraries: Set[str] = set()

    def _log(self, message: str, level: str = "info"):
        if self.status_callback:
            try:
                self.status_callback(message, level)
            except Exception:
                pass
        print(f"[{level.upper()}] {message}")

    def get_fixed_drives(self) -> List[str]:
        """
        Retrieves a list of local fixed disk drives to scan.
        Filters out CD-ROMs, floppy drives, and network shares to prevent long latencies.
        """
        drives = []
        if IS_WINDOWS:
            try:
                # Use Windows API via ctypes for speed and accuracy
                bitmask = ctypes.windll.kernel32.GetLogicalDrives()
                for i in range(26):
                    if bitmask & (1 << i):
                        drive_letter = f"{chr(65 + i)}:\\"
                        # Check drive type (DRIVE_FIXED = 3)
                        # Avoid DRIVE_REMOVABLE = 2, DRIVE_REMOTE = 4, DRIVE_CDROM = 5, DRIVE_RAMDISK = 6
                        drive_type = ctypes.windll.kernel32.GetDriveTypeW(drive_letter)
                        if drive_type == 3:  # 3 = DRIVE_FIXED
                            drives.append(drive_letter)
            except Exception as e:
                self._log(f"Failed to query low-level drive types: {e}. Falling back to standard check.", "warning")
                # Fallback to general lookup
                for letter in "CDEFGHIJKLMNOPQRSTUVWXYZ":
                    drive = f"{letter}:\\"
                    if os.path.exists(drive):
                        drives.append(drive)
        else:
            # Unix-like system fallbacks
            for path in ["/usr/games", "/usr/share", "/home"]:
                if os.path.exists(path):
                    drives.append(path)
            # Add home directory path
            drives.append(os.path.expanduser("~"))
            
        return drives

    def scan_registry(self) -> Optional[str]:
        """
        Queries Windows registry keys for fast, instant Steam location lookup.
        Checks both HKLM and HKCU pathways on 32-bit and 64-bit systems.
        """
        if not IS_WINDOWS or winreg is None:
            return None

        self._log("Initiating fast registry lookup sequence...", "info")
        
        registry_paths = [
            (winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath"),
            (winreg.HKEY_LOCAL_MACHINE, r"Software\Valve\Steam", "InstallPath"),
            (winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SourceModInstallPath"),
            (winreg.HKEY_LOCAL_MACHINE, r"Software\Wow6432Node\Valve\Steam", "InstallPath")
        ]

        for hkey, subkey, value_name in registry_paths:
            try:
                with winreg.OpenKey(hkey, subkey, 0, winreg.KEY_READ) as key:
                    path, _ = winreg.QueryValueEx(key, value_name)
                    if path and os.path.exists(path):
                        clean_path = os.path.abspath(path.replace("/", "\\"))
                        self._log(f"Steam path located via Registry: {clean_path}", "success")
                        return clean_path
            except FileNotFoundError:
                continue
            except Exception as e:
                self._log(f"Registry access issue under {subkey}: {e}", "warning")

        return None

    def check_common_folders(self, drives: List[str]) -> Optional[str]:
        """
        Quickly tests well-known installation paths to avoid a heavy directory search.
        """
        self._log("Checking common system installation paths...", "info")
        for drive in drives:
            for subpath in self.COMMON_STEAM_SUBPATHS:
                test_path = os.path.join(drive, subpath)
                if os.path.exists(test_path):
                    resolved = os.path.abspath(test_path)
                    self._log(f"Steam path located via common path search: {resolved}", "success")
                    return resolved
        return None

    def _search_drive_for_steam(self, drive: str) -> Optional[str]:
        """
        Performs a deep smart-scan on a single drive, skipping system file areas
        to prevent PermissionError delays and speed up lookup.
        """
        self._log(f"Deep scanning drive {drive} for Steam folders...", "info")
        try:
            for root, dirs, files in os.walk(drive, topdown=True):
                # Prune excluded directories inplace to bypass them during recursion
                dirs[:] = [
                    d for d in dirs 
                    if d.lower() not in self.EXCLUDE_DIRS and not d.startswith(".")
                ]
                
                # Check if "steam.exe" exists in this directory (case-insensitive for safety)
                for f in files:
                    if f.lower() == "steam.exe":
                        candidate = os.path.abspath(root)
                        # Filter out false-positves from temporary/incomplete folders
                        if os.path.exists(os.path.join(candidate, "steamapps")):
                            return candidate
        except PermissionError:
            pass
        except Exception as e:
            self._log(f"Error scanning {drive}: {e}", "warning")
        return None

    def deep_system_scan(self, drives: List[str]) -> Optional[str]:
        """
        Runs multithreaded concurrent scans on all fixed drives to isolate the SteamPath.
        """
        self._log("No fast paths succeeded. Launching optimized multi-drive deep scan...", "warning")
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(drives)) as executor:
            futures = {executor.submit(self._search_drive_for_steam, d): d for d in drives}
            for future in concurrent.futures.as_completed(futures):
                result = future.result()
                if result:
                    # Cancel remaining tasks if possible and return finding
                    self._log(f"Deep scan successfully located Steam: {result}", "success")
                    return result
        return None

    def parse_library_folders(self, steam_path: str) -> List[str]:
        """
        Parses 'libraryfolders.vdf' to discover additional gaming directories 
        created on secondary drives.
        """
        libraries = []
        vdf_path = os.path.join(steam_path, "steamapps", "libraryfolders.vdf")
        
        if not os.path.exists(vdf_path):
            return libraries

        self._log("Found Steam library layout manifest. Analyzing secondary paths...", "info")
        try:
            with open(vdf_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
                
            # Regex pattern to match "path" value fields
            matches = re.findall(r'"path"\s+"([^"]+)"', content, re.IGNORECASE)
            for match in matches:
                normalized = os.path.abspath(match.replace("\\\\", "\\"))
                if os.path.exists(normalized):
                    libraries.append(normalized)
                    self._log(f"Discovered secondary Steam Library path: {normalized}", "success")
        except Exception as e:
            self._log(f"Error parsing libraryfolders.vdf: {e}", "warning")
            
        return libraries

    def resolve_architecture_nodes(self, steam_path: str) -> Dict[str, str]:
        """
        Builds the detailed structural dictionary including fallback values.
        """
        steamapps_path = os.path.join(steam_path, "steamapps")
        depotcache_path = os.path.join(steamapps_path, "depotcache")
        
        # Verify if depotcache is pre-allocated, fallback to steamapps if not found
        node_status = "depotcache"
        if os.path.exists(depotcache_path):
            manifest_target = depotcache_path
        else:
            self._log("Sub-directory depotcache is absent. Selecting steamapps as fallback manifest node.", "info")
            manifest_target = steamapps_path
            node_status = "steamapps_fallback"

        return {
            "status": "success",
            "steam_root": os.path.abspath(steam_path),
            "steamapps": os.path.abspath(steamapps_path),
            "manifest_node": os.path.abspath(manifest_target),
            "node_type": node_status
        }

    def execute_auto_scan(self) -> Dict[str, str]:
        """
        Orchestrates the entire lookup cycle using tiered steps for maximized efficiency:
        1. Registry query (Instant)
        2. Broad lookup in common default paths (Fast)
        3. Multitasked drive scan (Fallback)
        """
        self._log("Starting 'Yassine steam' Auto-Scan process...", "info")
        
        # Phase 1: Registry Lookup
        steam_path = self.scan_registry()
        
        # Phase 2: Commonly installed pathways
        drives = self.get_fixed_drives()
        if not steam_path:
            steam_path = self.check_common_folders(drives)

        # Phase 3: Deep drive-wide scan
        if not steam_path:
            steam_path = self.deep_system_scan(drives)

        # Build output structure
        if steam_path and os.path.exists(steam_path):
            scan_report = self.resolve_architecture_nodes(steam_path)
            # Find any extra libraries
            secondary_libs = self.parse_library_folders(steam_path)
            scan_report["secondary_libraries"] = secondary_libs
            self._log(f"Scan complete. Found Steam at {steam_path} with {len(secondary_libs)} secondary storage nodes.", "success")
            return scan_report
        else:
            self._log("Steam core files could not be detected automatically.", "error")
            return {
                "status": "failed",
                "error": "Steam installation directory not found.",
                "drives_evaluated": drives
            }


# Demonstration & Interface usage
if __name__ == "__main__":
    def sample_gui_callback(msg: str, level: str):
        # This mirrors a thread-safe message dispatch system for GUI updates
        sys.stdout.flush()

    scanner = SteamScanner(status_callback=sample_gui_callback)
    results = scanner.execute_auto_scan()
    
    print("\n--- SCAN OUTPUT SUMMARY ---")
    for key, val in results.items():
        print(f"{key}: {val}")
