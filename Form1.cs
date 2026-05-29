using System;
using System.Collections.Generic;
using System.Drawing;
using System.Windows.Forms;
using Guna.UI2.WinForms;
using Terminal2099.Core;

namespace Terminal2099
{
    public partial class Form1 : Form
    {
        private TerminalVaultManager _vaultManager;
        private bool _isOnlineHubActive = false;
        
        // UI Components for Navigation
        private Guna2Panel pnlNavHub;
        private Guna2Button btnDashboard;
        private Guna2Button btnAssetVault;
        private Guna2Button btnOnlineHub;
        private Guna2Button btnSettings;

        // Main View Panels
        private Guna2Panel pnlDashboard;
        private Guna2Panel pnlAssetVault;
        private Guna2Panel pnlSettings;

        // Shared Controls
        private Guna2Button btnGenerate;
        private Guna2TextBox txtForceAppID;
        private FlowLayoutPanel flowAssetVault;
        private Label lblSearchTitle;
        private Guna2TextBox txtSearch;
        private RichTextBox rtbLogs;

        public Form1()
        {
            InitializeComponent();
            _vaultManager = new TerminalVaultManager();
            
            // Initial Data Load
            _vaultManager.LoadInitialData();
            _vaultManager.LoadConfig();
            
            // Setup Main Panels (Cite: 12, 13)
            SetupMainPanels();

            // Setup Professional Navigation Hub (Cite: 13, 16)
            SetupNavigationHub();
            
            // Apply Saved Config
            ApplyConfig();

            // Default View: Dashboard (Cite: 12)
            SwitchToDashboard();
            
            // Setup Search Integration (Context-Aware)
            txtSearch.TextChanged += TxtSearch_TextChanged;
        }

        private void ApplyConfig()
        {
            if (!string.IsNullOrEmpty(_vaultManager.Config.BackgroundPath) && System.IO.File.Exists(_vaultManager.Config.BackgroundPath))
            {
                this.BackgroundImage = Image.FromFile(_vaultManager.Config.BackgroundPath);
                this.BackgroundImageLayout = ImageLayout.Stretch;
            }
            ApplyTheme(_vaultManager.Config.IsDarkMode);
        }

        private void ApplyTheme(bool isDarkMode)
        {
            Color bgColor = isDarkMode ? Color.FromArgb(10, 10, 10) : Color.FromArgb(240, 240, 240);
            Color fgColor = isDarkMode ? Color.White : Color.Black;
            Color panelColor = isDarkMode ? Color.FromArgb(15, 15, 15) : Color.FromArgb(230, 230, 230);

            pnlDashboard.FillColor = bgColor;
            pnlAssetVault.FillColor = bgColor;
            pnlSettings.FillColor = panelColor;

            foreach (Control c in pnlSettings.Controls)
            {
                if (c is Label) c.ForeColor = isDarkMode ? Color.SpringGreen : Color.DarkGreen;
            }
        }

        // --- Setup Main Panels: Container Management ---
        private void SetupMainPanels()
        {
            // Dashboard Panel
            pnlDashboard = new Guna2Panel
            {
                Dock = DockStyle.Fill,
                FillColor = Color.FromArgb(10, 10, 10),
                Visible = false
            };
            Label lblDash = new Label { 
                Text = "TERMINAL DASHBOARD", 
                ForeColor = Color.SpringGreen, 
                Font = new Font("Segoe UI", 18, FontStyle.Bold),
                Location = new Point(20, 20),
                AutoSize = true
            };
            pnlDashboard.Controls.Add(lblDash);

            // Asset Vault Panel (Hosts the existing flow layout and search)
            pnlAssetVault = new Guna2Panel
            {
                Dock = DockStyle.Fill,
                FillColor = Color.FromArgb(10, 10, 10),
                Visible = false
            };
            
            // Generate Button
            btnGenerate = new Guna2Button {
                Text = "GENERATE MANIFEST",
                Size = new Size(200, 40),
                Location = new Point(20, 20),
                FillColor = Color.FromArgb(30, 30, 30),
                BorderColor = Color.SpringGreen,
                BorderThickness = 1,
                ForeColor = Color.SpringGreen,
                Font = new Font("Segoe UI", 9, FontStyle.Bold)
            };
            btnGenerate.Click += btnGenerate_Click;
            pnlAssetVault.Controls.Add(btnGenerate);

            // Force AppID Box
            txtForceAppID = new Guna2TextBox {
                PlaceholderText = "Force AppID",
                Size = new Size(150, 35),
                Location = new Point(230, 22),
                FillColor = Color.FromArgb(25, 25, 25),
                BorderColor = Color.FromArgb(45, 45, 45)
            };
            pnlAssetVault.Controls.Add(txtForceAppID);

            // Move existing controls to this panel if they were on the form
            if (flowAssetVault != null)
            {
                flowAssetVault.Location = new Point(20, 80);
                pnlAssetVault.Controls.Add(flowAssetVault);
            }
            if (txtSearch != null)
            {
                txtSearch.Location = new Point(400, 22);
                pnlAssetVault.Controls.Add(txtSearch);
            }
            if (lblSearchTitle != null) pnlAssetVault.Controls.Add(lblSearchTitle);

            // Settings Panel
            pnlSettings = new Guna2Panel
            {
                Dock = DockStyle.Fill,
                FillColor = Color.FromArgb(15, 15, 15),
                Visible = false
            };
            SetupSettingsContent();

            this.Controls.Add(pnlDashboard);
            this.Controls.Add(pnlAssetVault);
            this.Controls.Add(pnlSettings);
        }

        private void SetupSettingsContent()
        {
            Label lblTitle = new Label { 
                Text = "SYSTEM SETTINGS", 
                ForeColor = Color.SpringGreen, 
                Font = new Font("Segoe UI", 16, FontStyle.Bold),
                Location = new Point(30, 30),
                AutoSize = true
            };
            
            // Background Changer
            Guna2Button btnWallpaper = new Guna2Button {
                Text = "CHANGE WALLPAPER",
                Size = new Size(250, 40),
                Location = new Point(30, 80),
                FillColor = Color.FromArgb(30, 30, 30),
                BorderRadius = 6,
                BorderThickness = 1,
                BorderColor = Color.SpringGreen
            };
            btnWallpaper.Click += (s, e) => {
                using (OpenFileDialog ofd = new OpenFileDialog { Filter = "Image Files|*.jpg;*.jpeg;*.png;*.bmp" })
                {
                    if (ofd.ShowDialog() == DialogResult.OK)
                    {
                        _vaultManager.Config.BackgroundPath = ofd.FileName;
                        this.BackgroundImage = Image.FromFile(ofd.FileName);
                        this.BackgroundImageLayout = ImageLayout.Stretch;
                        _vaultManager.SaveConfig();
                        AppendLog($"[SETTINGS] Background updated to: {ofd.FileName}", Color.SpringGreen);
                    }
                }
            };

            // Theme Toggle
            Label lblTheme = new Label { Text = "TERMINAL GREEN THEME", ForeColor = Color.White, Location = new Point(30, 140), AutoSize = true };
            Guna2ToggleSwitch swTheme = new Guna2ToggleSwitch {
                Location = new Point(200, 138),
                Checked = !_vaultManager.Config.IsDarkMode,
                CheckedState = { FillColor = Color.SpringGreen }
            };
            swTheme.CheckedChanged += (s, e) => {
                _vaultManager.Config.IsDarkMode = !swTheme.Checked;
                ApplyTheme(_vaultManager.Config.IsDarkMode);
                _vaultManager.SaveConfig();
                AppendLog($"[SETTINGS] Theme switched to {(_vaultManager.Config.IsDarkMode ? "Dark Mode" : "Terminal Green")}", Color.SpringGreen);
            };

            // Account System
            Label lblAccount = new Label { Text = "USER ACCOUNT", ForeColor = Color.SpringGreen, Font = new Font("Segoe UI", 12, FontStyle.Bold), Location = new Point(30, 190), AutoSize = true };
            Guna2TextBox txtUser = new Guna2TextBox { PlaceholderText = "Username", Size = new Size(250, 35), Location = new Point(30, 220), FillColor = Color.FromArgb(25, 25, 25), BorderColor = Color.FromArgb(45, 45, 45), Text = _vaultManager.Config.Username };
            Guna2TextBox txtPass = new Guna2TextBox { PlaceholderText = "Password", Size = new Size(250, 35), Location = new Point(30, 265), FillColor = Color.FromArgb(25, 25, 25), BorderColor = Color.FromArgb(45, 45, 45), UseSystemPasswordChar = true };
            Guna2Button btnLogin = new Guna2Button { Text = "SAVE SESSION", Size = new Size(250, 40), Location = new Point(30, 315), FillColor = Color.FromArgb(30, 30, 30), BorderColor = Color.SpringGreen, BorderThickness = 1 };
            btnLogin.Click += (s, e) => {
                _vaultManager.Config.Username = txtUser.Text;
                _vaultManager.SaveConfig();
                AppendLog($"[ACCOUNT] Session saved for user: {txtUser.Text}", Color.SpringGreen);
            };

            Label lblAbout = new Label {
                Text = "About Terminal_2099\nVersion 1.0.5-STABLE\nDeveloped for High-Performance Asset Management.",
                ForeColor = Color.Gray,
                Font = new Font("Consolas", 9),
                Location = new Point(30, 380),
                Size = new Size(400, 100)
            };

            pnlSettings.Controls.Add(lblTitle);
            pnlSettings.Controls.Add(btnWallpaper);
            pnlSettings.Controls.Add(lblTheme);
            pnlSettings.Controls.Add(swTheme);
            pnlSettings.Controls.Add(lblAccount);
            pnlSettings.Controls.Add(txtUser);
            pnlSettings.Controls.Add(txtPass);
            pnlSettings.Controls.Add(btnLogin);
            pnlSettings.Controls.Add(lblAbout);
        }

        // --- Setup Navigation Hub: Horizontal Header Control ---
        private void SetupNavigationHub()
        {
            pnlNavHub = new Guna2Panel
            {
                Dock = DockStyle.Top,
                Height = 60,
                FillColor = Color.FromArgb(15, 15, 15),
                BorderThickness = 1,
                BorderColor = Color.FromArgb(30, 30, 30),
                Padding = new Padding(10, 5, 10, 5)
            };

            FlowLayoutPanel flowNav = new FlowLayoutPanel
            {
                Dock = DockStyle.Fill,
                FlowDirection = FlowDirection.LeftToRight,
                BackColor = Color.Transparent
            };

            // Button 1: DASHBOARD
            btnDashboard = CreateNavButton("DASHBOARD");
            btnDashboard.Click += (s, e) => SwitchToDashboard();
            
            // Button 2: ASSET VAULT
            btnAssetVault = CreateNavButton("ASSET VAULT");
            btnAssetVault.Click += (s, e) => SwitchToAssetVault();
            
            // Button 3: ONLINE HUB
            btnOnlineHub = CreateNavButton("ONLINE HUB");
            btnOnlineHub.Click += (s, e) => SwitchToOnlineHub();

            // Button 4: SETTINGS
            btnSettings = CreateNavButton("SETTINGS");
            btnSettings.Click += (s, e) => SwitchToSettings();

            flowNav.Controls.Add(btnDashboard);
            flowNav.Controls.Add(btnAssetVault);
            flowNav.Controls.Add(btnOnlineHub);
            flowNav.Controls.Add(btnSettings);
            
            pnlNavHub.Controls.Add(flowNav);
            this.Controls.Add(pnlNavHub);
            
            // Ensure Navigation is below Title Bar if any, but above main content
            pnlNavHub.BringToFront();
        }

        private Guna2Button CreateNavButton(string text)
        {
            return new Guna2Button
            {
                Text = text,
                Size = new Size(140, 40),
                FillColor = Color.FromArgb(30, 30, 30),
                ForeColor = Color.White,
                Font = new Font("Segoe UI", 9, FontStyle.Bold),
                BorderRadius = 6,
                BorderThickness = 1,
                BorderColor = Color.FromArgb(45, 45, 45),
                HoverState = { FillColor = Color.FromArgb(40, 40, 40), BorderColor = Color.SpringGreen },
                CheckedState = { FillColor = Color.SpringGreen, ForeColor = Color.Black },
                ButtonMode = Guna.UI2.WinForms.Enums.ButtonMode.RadioButton,
                Margin = new Padding(5, 5, 5, 5)
            };
        }

        // --- View Switching Logic ---

        private void SwitchToDashboard()
        {
            _isOnlineHubActive = false;
            ResetNavButtons();
            btnDashboard.Checked = true;
            btnDashboard.FillColor = Color.SpringGreen;
            btnDashboard.ForeColor = Color.Black;

            pnlDashboard.Visible = true;
            pnlAssetVault.Visible = false;
            pnlSettings.Visible = false;
            
            // Populate Global View with UI Update Callback
            _vaultManager.PopulateVaultUI(flowAssetVault, null, UpdateForceAppIDBox);
            AppendLog("[SYSTEM] Dashboard initialized. Global assets loaded.", Color.Cyan);
        }

        private void SwitchToAssetVault()
        {
            _isOnlineHubActive = false;
            ResetNavButtons();
            btnAssetVault.Checked = true;
            btnAssetVault.FillColor = Color.SpringGreen;
            btnAssetVault.ForeColor = Color.Black;

            pnlDashboard.Visible = false;
            pnlAssetVault.Visible = true;
            pnlSettings.Visible = false;
            
            // Show filtered list view (Cite: 13)
            _vaultManager.PopulateVaultUI(flowAssetVault, null, UpdateForceAppIDBox);
            AppendLog("[VAULT] Asset Vault active. Ready for discovery.", Color.Cyan);
        }

        private void SwitchToOnlineHub()
        {
            _isOnlineHubActive = true;
            ResetNavButtons();
            btnOnlineHub.Checked = true;
            btnOnlineHub.FillColor = Color.SpringGreen;
            btnOnlineHub.ForeColor = Color.Black;

            pnlDashboard.Visible = false;
            pnlAssetVault.Visible = true;
            pnlSettings.Visible = false;
            
            // Show grid of games where isOnline == true (Cite: 2, 10, 17, 19)
            // This clears the panel and loops through isOnline status
            _vaultManager.ShowOnlineHub(flowAssetVault, UpdateForceAppIDBox);
            
            AppendLog("[ONLINE] Online Hub active. SpringGreen protocol enabled.", Color.SpringGreen);
        }

        private void SwitchToSettings()
        {
            _isOnlineHubActive = false;
            ResetNavButtons();
            btnSettings.Checked = true;
            btnSettings.FillColor = Color.SpringGreen;
            btnSettings.ForeColor = Color.Black;

            pnlDashboard.Visible = false;
            pnlAssetVault.Visible = false;
            pnlSettings.Visible = true;

            AppendLog("[SETTINGS] System configuration panel active.", Color.SpringGreen);
        }

        private void ResetNavButtons()
        {
            Color idleColor = Color.FromArgb(30, 30, 30);
            btnDashboard.FillColor = idleColor;
            btnDashboard.ForeColor = Color.White;
            btnAssetVault.FillColor = idleColor;
            btnAssetVault.ForeColor = Color.White;
            btnOnlineHub.FillColor = idleColor;
            btnOnlineHub.ForeColor = Color.White;
            btnSettings.FillColor = idleColor;
            btnSettings.ForeColor = Color.White;
        }

        // --- Dynamic Manifest: Update 'Force AppID' box (Cite: 14) ---
        private void UpdateForceAppIDBox(string appId, string name)
        {
            if (txtForceAppID != null)
            {
                txtForceAppID.Text = appId;
                AppendLog($"[MANIFEST] Prepared AppID {appId} ({name}) for generation.", Color.SpringGreen);
            }
        }

        // --- Search Integration: Context-Aware Searching (Cite: 1, 10) ---
        private void TxtSearch_TextChanged(object sender, EventArgs e)
        {
            string query = txtSearch.Text.Trim();
            _vaultManager.SearchVault(flowAssetVault, query, _isOnlineHubActive, UpdateForceAppIDBox);
            
            if (flowAssetVault.Controls.Count == 0)
            {
                AppendLog($"[SEARCH] No assets found for '{query}' in current context.", Color.Orange);
            }
        }

        // --- Generate Manifest Logic (Cite: 15) ---
        private void btnGenerate_Click(object sender, EventArgs e)
        {
            string appId = txtForceAppID.Text.Trim();
            if (string.IsNullOrEmpty(appId))
            {
                AppendLog("[ERROR] No AppID specified. Select an asset from the vault first.", Color.Red);
                return;
            }

            string gameName = "Unknown_Asset";
            var asset = _vaultManager.GetAssets().Find(a => a.appId == appId);
            if (asset != null) gameName = asset.name;

            AppendLog($"[AUTOMATION] Starting multi-step generation for {gameName}...", Color.Cyan);

            // Run in background task to not block UI
            System.Threading.Tasks.Task.Run(() => {
                ManifestAutomation engine = new ManifestAutomation();
                engine.ExecuteWorkflow(appId, gameName, (msg, color) => {
                    this.Invoke(new Action(() => AppendLog(msg, color)));
                });

                // Update Status (Cite: 12, 13)
                this.Invoke(new Action(() => {
                    _vaultManager.UpdateAssetStatus(appId, "ACTIVE");
                    _vaultManager.PopulateVaultUI(flowAssetVault, null, UpdateForceAppIDBox);
                }));
            });
        }

        // Helper for logging
        private void AppendLog(string msg, Color color)
        {
            if (rtbLogs != null)
            {
                rtbLogs.SelectionStart = rtbLogs.TextLength;
                rtbLogs.SelectionLength = 0;
                rtbLogs.SelectionColor = color;
                rtbLogs.AppendText($"[{DateTime.Now:HH:mm:ss}] {msg}\n");
                rtbLogs.ScrollToCaret();
            }
            Console.WriteLine(msg);
        }

        // --- Layout Fixes: Force Dimensions (Cite: 17, 19) ---
        protected override void OnResize(EventArgs e)
        {
            base.OnResize(e);
            if (flowAssetVault != null)
            {
                flowAssetVault.AutoScroll = true;
                // Force minimum size to prevent width(-1) errors
                if (flowAssetVault.Width < 800) flowAssetVault.Width = 800;
                if (flowAssetVault.Height < 500) flowAssetVault.Height = 500;
            }
        }
    }
}
