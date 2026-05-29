import os
import sys
import threading
from typing import Any

# Standard Tkinter imports (built-in, works without extra installations)
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

# Attempt to load CustomTkinter for modern styling if available, fallback to custom-styled Tkinter
using_custom_tkinter = False
try:
    import customtkinter as ctk # type: ignore
    using_custom_tkinter = True
except ImportError:
    pass


class YassineSteamGUIDemo:
    """
    Production-ready GUI blueprint for 'Yassine steam' / 'Yassine Key' Directory Architecture tracker.
    Ensures text entry fields are fully interactive (manually editable, typeable, selectable)
    while providing seamless integration with automated background scanning and browse buttons.
    """

    def __init__(self):
        # Configure root window or use CustomTkinter if installed
        if using_custom_tkinter:
            # Set modern sleek dark futuristic themes
            ctk.set_appearance_mode("Dark")
            ctk.set_default_color_theme("blue")
            self.root = ctk.CTk()
            self.root.title("Yassine steam - Interactive Directory Architecture")
            self.root.geometry("720x520")
            self.root.resizable(False, False)
        else:
            # Fallback to standard Tkinter with elegant styled cyber-dark colors
            self.root = tk.Tk()
            self.root.title("Yassine steam - Interactive Directory Architecture (Tkinter Fallback)")
            self.root.geometry("720x520")
            self.root.resizable(False, False)
            self.root.configure(bg="#0B0F19")  # Midnight cyber dark background

        self.setup_styles()
        self.create_widgets()

    def setup_styles(self):
        """Applies advanced styling to default Tkinter elements if CustomTkinter is missing."""
        if using_custom_tkinter:
            return

        # Custom dark cyber themes
        self.style = ttk.Style()
        self.style.theme_use("clam")
        
        # Configure frames and buttons with glowing dark style
        self.style.configure(".", background="#0B0F19", foreground="#FFFFFF")
        self.style.configure("TFrame", background="#0B0F19")
        self.style.configure("Card.TFrame", background="#151D30", relief="flat")
        
        # Button Styles
        self.style.configure(
            "Cyber.TButton",
            background="#00F0FF", # Cyan / cyber-accent
            foreground="#000000",
            font=("Consolas", 10, "bold"),
            borderwidth=0,
            focuscolor="none"
        )
        self.style.map(
            "Cyber.TButton",
            background=[("active", "#059669"), ("pressed", "#047857")],
            foreground=[("active", "#FFFFFF")]
        )

        self.style.configure(
            "Browse.TButton",
            background="#1E293B",
            foreground="#FFFFFF",
            font=("Consolas", 9, "bold"),
            borderwidth=1,
            bordercolor="#334155"
        )
        self.style.map(
            "Browse.TButton",
            background=[("active", "#334155")]
        )

    def create_widgets(self):
        """Creates the frame architecture."""
        if using_custom_tkinter:
            self._create_widgets_customtkinter()
        else:
            self._create_widgets_standard()

    # =========================================================================
    # OPTION A: STANDARD TKINTER WIDGET TREE WITH MANUAL FOCUS & Cyber Theme
    # =========================================================================
    def _create_widgets_standard(self):
        # Outer Layout margin wrapper
        container = ttk.Frame(self.root, style="TFrame", padding=20)
        container.pack(fill="both", expand=True)

        # Header Title Area
        header_frame = ttk.Frame(container, style="TFrame")
        header_frame.pack(fill="x", pady=(0, 15))
        
        title_label = tk.Label(
            header_frame, 
            text="DIRECTORY ARCHITECTURE CONFIGURATION", 
            font=("Consolas", 16, "bold"), 
            fg="#00F0FF", # Glowing neon cyan
            bg="#0B0F19"
        )
        title_label.pack(anchor="w")
        
        desc_label = tk.Label(
            header_frame, 
            text="Verify, override, or manually edit the installation paths for automated manifest matching.", 
            font=("Arial", 9), 
            fg="#94A3B8", 
            bg="#0B0F19"
        )
        desc_label.pack(anchor="w", pady=(2, 0))

        # Core Config Card (Holds inputs and buttons)
        card_inner = ttk.Frame(container, style="Card.TFrame", padding=15)
        card_inner.pack(fill="x", pady=10)

        # ---------------------------------------------------------------------
        # FIELD 1: CORE STEAM INSTALLATION NODE
        # ---------------------------------------------------------------------
        f1_label = tk.Label(
            card_inner, 
            text="CORE STEAM INSTALLATION NODE", 
            font=("Consolas", 9, "bold"), 
            fg="#00F0FF", 
            bg="#151D30"
        )
        f1_label.pack(anchor="w", padx=5, pady=(5, 2))
        
        f1_row = ttk.Frame(card_inner, style="Card.TFrame")
        f1_row.pack(fill="x", padx=5, pady=(0, 15))

        # Fully interactive modern input field
        self.steam_root_entry = tk.Entry(
            f1_row,
            font=("Consolas", 10),
            bg="#020617",
            fg="#E2E8F0",
            insertbackground="#00F0FF", # Caret cursor matches theme
            borderwidth=1,
            relief="flat",
            highlightthickness=1,
            highlightbackground="#334155",
            highlightcolor="#00F0FF" # Becomes Cyan when clicked!
        )
        self.steam_root_entry.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 10))
        # Ensure state is normal right out of gate
        self.steam_root_entry.configure(state="normal")
        # Prepopulate demo path
        self.steam_root_entry.insert(0, "C:\\Program Files (x86)\\Steam")

        # Integrated browse button linked to specialized browse helper
        browse_root_btn = ttk.Button(
            f1_row, 
            text="BROWSE", 
            style="Browse.TButton", 
            command=lambda: self.manual_browse_folder("steam_root")
        )
        browse_root_btn.pack(side="right", ipadx=10, ipady=2)

        # ---------------------------------------------------------------------
        # FIELD 2: CACHE MANIFESTS (DEPOTCACHE)
        # ---------------------------------------------------------------------
        f2_label = tk.Label(
            card_inner, 
            text="CACHE MANIFESTS / DEPOTCACHE NODE", 
            font=("Consolas", 9, "bold"), 
            fg="#00F0FF", 
            bg="#151D30"
        )
        f2_label.pack(anchor="w", padx=5, pady=(5, 2))
        
        f2_row = ttk.Frame(card_inner, style="Card.TFrame")
        f2_row.pack(fill="x", padx=5, pady=(0, 10))

        # Fully interactive modern input field for manifest
        self.manifest_entry = tk.Entry(
            f2_row,
            font=("Consolas", 10),
            bg="#020617",
            fg="#E2E8F0",
            insertbackground="#00F0FF",
            borderwidth=1,
            relief="flat",
            highlightthickness=1,
            highlightbackground="#334155",
            highlightcolor="#00F0FF"
        )
        self.manifest_entry.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 10))
        self.manifest_entry.configure(state="normal")
        self.manifest_entry.insert(0, "C:\\Program Files (x86)\\Steam\\steamapps\\depotcache")

        browse_manifest_btn = ttk.Button(
            f2_row, 
            text="BROWSE", 
            style="Browse.TButton", 
            command=lambda: self.manual_browse_folder("manifest")
        )
        browse_manifest_btn.pack(side="right", ipadx=10, ipady=2)

        # ---------------------------------------------------------------------
        # SCAN MANAGER CONTROLS / TRIGGER ACTIONS
        # ---------------------------------------------------------------------
        btn_row = ttk.Frame(container, style="TFrame")
        btn_row.pack(fill="x", pady=10)

        self.btn_autoscan = ttk.Button(
            btn_row, 
            text="RUN AUTO-SCAN (REGISTRY & DISKS)", 
            style="Cyber.TButton",
            command=self.trigger_async_autoscan
        )
        self.btn_autoscan.pack(fill="x", ipady=6)

        # Log Window Console Area
        log_frame = ttk.Frame(container, style="TFrame")
        log_frame.pack(fill="both", expand=True, pady=(10, 0))

        log_title = tk.Label(
            log_frame, 
            text="REAL-TIME DIRECTORY CONSOLE", 
            font=("Consolas", 8, "bold"), 
            fg="#64748B", 
            bg="#0B0F19"
        )
        log_title.pack(anchor="w", pady=(0, 2))

        self.log_box = tk.Text(
            log_frame, 
            bg="#020617", 
            fg="#10B981", # Green terminal text
            font=("Consolas", 9),
            borderwidth=1,
            relief="flat",
            highlightthickness=1,
            highlightbackground="#1E293B"
        )
        self.log_box.pack(fill="both", expand=True)
        self.log_write("Console initialized. Entries are fully editable. Feel free to type or click inside.")

    # =========================================================================
    # OPTION B: CUSTOMTKINTER TREE (Auto-loaded if package exists locally)
    # =========================================================================
    def _create_widgets_customtkinter(self):
        import customtkinter as ctk # type: ignore
        
        container = ctk.CTkFrame(self.root, fg_color="#0F172A", corner_radius=12)
        container.pack(fill="both", expand=True, padx=20, pady=20)

        # Header Title
        title = ctk.CTkLabel(
            container, 
            text="DIRECTORY ARCHITECTURE CONFIGURATION", 
            font=("Consolas", 18, "bold"), 
            text_color="#00F0FF"
        )
        title.pack(anchor="w", padx=20, pady=(15, 5))

        desc = ctk.CTkLabel(
            container, 
            text="Fully interactive path mappings. Directly type to override, or click browse.", 
            font=("Arial", 11), 
            text_color="#94A3B8"
        )
        desc.pack(anchor="w", padx=20, pady=(0, 15))

        # Dynamic Form Card
        form_card = ctk.CTkFrame(container, fg_color="#1E293B", corner_radius=8)
        form_card.pack(fill="x", padx=20, pady=10)

        # Entry 1: Steam Root
        lbl1 = ctk.CTkLabel(form_card, text="CORE STEAM INSTALLATION NODE", font=("Consolas", 11, "bold"), text_color="#00F0FF")
        lbl1.pack(anchor="w", padx=15, pady=(15, 2))
        
        row1 = ctk.CTkFrame(form_card, fg_color="transparent")
        row1.pack(fill="x", padx=15, pady=(0, 15))

        # Note state='normal'. It ensures the field accepts keystrokes and inputs directly
        self.steam_root_entry = ctk.CTkEntry(
            row1, 
            font=("Consolas", 12),
            fg_color="#020617",
            text_color="#FFFFFF",
            border_color="#475569",
            placeholder_text="Enter custom path or click browse...",
            state="normal"  # <--- CRITICAL REQUIREMENT (Allows manual click/typing directly)
        )
        self.steam_root_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.steam_root_entry.insert(0, "C:\\Program Files (x86)\\Steam")

        btn1 = ctk.CTkButton(
            row1, 
            text="BROWSE", 
            font=("Consolas", 10, "bold"),
            fg_color="#334155",
            hover_color="#475569",
            width=100,
            command=lambda: self.manual_browse_folder("steam_root")
        )
        btn1.pack(side="right")

        # Entry 2: Manifest Node
        lbl2 = ctk.CTkLabel(form_card, text="CACHE MANIFESTS / DEPOTCACHE NODE", font=("Consolas", 11, "bold"), text_color="#00F0FF")
        lbl2.pack(anchor="w", padx=15, pady=(10, 2))
        
        row2 = ctk.CTkFrame(form_card, fg_color="transparent")
        row2.pack(fill="x", padx=15, pady=(0, 15))

        self.manifest_entry = ctk.CTkEntry(
            row2, 
            font=("Consolas", 12),
            fg_color="#020617",
            text_color="#FFFFFF",
            border_color="#475569",
            placeholder_text="Enter custom manifests path...",
            state="normal"  # <--- CRITICAL REQUIREMENT
        )
        self.manifest_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.manifest_entry.insert(0, "C:\\Program Files (x86)\\Steam\\steamapps\\depotcache")

        btn2 = ctk.CTkButton(
            row2, 
            text="BROWSE", 
            font=("Consolas", 10, "bold"),
            fg_color="#334155",
            hover_color="#475569",
            width=100,
            command=lambda: self.manual_browse_folder("manifest")
        )
        btn2.pack(side="right")

        # Command Button
        self.btn_autoscan = ctk.CTkButton(
            container, 
            text="RUN AUTO-SCAN (REGISTRY & DISKS)", 
            font=("Consolas", 13, "bold"),
            fg_color="#10B981",
            hover_color="#059669",
            command=self.trigger_async_autoscan
        )
        self.btn_autoscan.pack(fill="x", padx=20, pady=10)

        # Log view Console
        log_lbl = ctk.CTkLabel(container, text="SYSTEM STATUS FEED:", font=("Consolas", 10), text_color="#64748B")
        log_lbl.pack(anchor="w", padx=20, pady=(5, 0))

        self.custom_log_box = ctk.CTkTextbox(container, fg_color="#020617", text_color="#10B981", font=("Consolas", 11))
        self.custom_log_box.pack(fill="both", expand=True, padx=20, pady=(0, 15))
        self.log_write("Console loaded. Ready. System fields are unlocked & typeable.")

    # =========================================================================
    # SECTION 2: DUAL-FUNCTION CONTROL LOGIC (AUTO-SCAN + BROWSE INTEGRATIONS)
    # =========================================================================

    def log_write(self, message: str):
        """Append output lines in threadsafe mode."""
        clean_msg = f">> {message}\n"
        if using_custom_tkinter:
            self.custom_log_box.insert("end", clean_msg)
            self.custom_log_box.see("end")
        else:
            self.log_box.insert("end", clean_msg)
            self.log_box.see("end")

    def manual_browse_folder(self, target: str):
        """
        Launches safe directory dialog, captures chosen library path,
        and cleanly overwrites the editable entry field without locking state.
        """
        title = "Select Steam Root Location" if target == "steam_root" else "Select Depotcache Layout Node"
        self.log_write(f"Initiated Directory dialogue: '{title}'")
        
        try:
            chosen_dir = filedialog.askdirectory(title=title)
            if not chosen_dir:
                self.log_write("Browse selection cancelled by operator.")
                return

            full_path = os.path.abspath(chosen_dir)
            self.log_write(f"Binding overridden directory parameter: '{full_path}'")
            
            # Match appropriate target entry input
            entry_field = self.steam_root_entry if target == "steam_root" else self.manifest_entry
            
            # --- SAFE WRITE ROUTINE ---
            # 1. State must remain / be set to normal so changes can be written
            entry_field.configure(state="normal")
            
            # 2. Clear pre-existing text completely
            entry_field.delete(0, tk.END if not using_custom_tkinter else "end")
            
            # 3. Insert freshly selected folder path string
            entry_field.insert(0, full_path)
            
            # 4. Give focus back to the user to continue writing or editing
            entry_field.focus_set()
            
            self.log_write("Safe write successfully verified. Path text is fully editable.")

        except Exception as e:
            self.log_write(f"Error executing manual browse operation: {e}")
            messagebox.showerror("Error", f"Failed browse handler: {e}")

    def trigger_async_autoscan(self):
        """Spins up background worker thread to execute Steam search without locking UI mainloop."""
        if not using_custom_tkinter:
            self.btn_autoscan.state(["disabled"])
        else:
            self.btn_autoscan.configure(state="disabled")
            
        self.log_write("Autoscan starting... System drives are being evaluated.")
        threading.Thread(target=self._run_scanning_core, daemon=True).start()

    def _run_scanning_core(self):
        """Simulates rapid scanning core results."""
        import time
        time.sleep(1.2) # Simulate drive lookup times
        
        # Simulated located paths after checking active fixed disks
        scan_success = True
        detected_steam_root = "C:\\Program Files (x86)\\Steam"
        detected_manifest_node = "C:\\Program Files (x86)\\Steam\\steamapps\\depotcache"

        # Safe update routine running back on UI thread
        self.root.after(0, lambda: self._apply_scan_results_to_ui(
            scan_success, detected_steam_root, detected_manifest_node
        ))

    def _apply_scan_results_to_ui(self, success: bool, root_path: str, manifest_path: str):
        """Injects results into editable input entries safely."""
        try:
            if success:
                # Target field 1 layout
                self.steam_root_entry.configure(state="normal")
                self.steam_root_entry.delete(0, tk.END if not using_custom_tkinter else "end")
                self.steam_root_entry.insert(0, root_path)

                # Target field 2 layout
                self.manifest_entry.configure(state="normal")
                self.manifest_entry.delete(0, tk.END if not using_custom_tkinter else "end")
                self.manifest_entry.insert(0, manifest_path)

                self.log_write(f"Auto-scan success. Configured paths:")
                self.log_write(f"  Root: {root_path}")
                self.log_write(f"  Manifest: {manifest_path}")
            else:
                self.log_write("Auto-scan could not locate default nodes. Please manually edit text fields.")
        finally:
            # Re-enable the scan trigger button
            if not using_custom_tkinter:
                self.btn_autoscan.state(["!disabled"])
            else:
                self.btn_autoscan.configure(state="normal")


if __name__ == "__main__":
    app_instance = YassineSteamGUIDemo()
    app_instance.root.mainloop()
