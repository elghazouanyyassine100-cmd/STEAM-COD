using System;
using System.Collections.Generic;
using System.Drawing;
using System.Windows.Forms;
using Guna.UI2.WinForms; // Ensure Guna.UI2 is installed
using Newtonsoft.Json;
using System.IO;

namespace Terminal2099.Core
{
    public class TerminalConfig
    {
        public string BackgroundPath { get; set; }
        public string Username { get; set; }
        public bool IsDarkMode { get; set; } = true;
        public string DefaultDirectory { get; set; }
    }

    public class GameAsset
    {
        public string appId { get; set; }
        public string name { get; set; }
        public string size { get; set; }
        public string status { get; set; }
        public string header_image { get; set; }
        public bool isOnline { get; set; }
    }

    public class TerminalVaultManager
    {
        private List<GameAsset> _assets = new List<GameAsset>();
        private const string VaultFile = "game_vault.json";

        private TerminalConfig _config = new TerminalConfig();

        public TerminalConfig Config => _config;

        public void LoadConfig()
        {
            if (File.Exists("config.json"))
            {
                try
                {
                    _config = JsonConvert.DeserializeObject<TerminalConfig>(File.ReadAllText("config.json"));
                }
                catch { _config = new TerminalConfig(); }
            }
        }

        public void SaveConfig()
        {
            File.WriteAllText("config.json", JsonConvert.SerializeObject(_config, Formatting.Indented));
        }

        // --- LoadInitialData: Categorized Offline/Online Groups ---
        public void LoadInitialData()
        {
            _assets.Clear();

            // Offline Group
            _assets.Add(new GameAsset { appId = "1593500", name = "God of War", size = "68.4 GB", status = "VAULTED", isOnline = false, header_image = "https://cdn.akamai.steamstatic.com/steam/apps/1593500/header.jpg" });
            _assets.Add(new GameAsset { appId = "413150", name = "Stardew Valley", size = "0.6 GB", status = "VAULTED", isOnline = false, header_image = "https://cdn.akamai.steamstatic.com/steam/apps/413150/header.jpg" });

            // Online Group (Cite: 13, 16)
            _assets.Add(new GameAsset { appId = "1167450", name = "ARC Raiders", size = "45.0 GB", status = "DISCOVERED", isOnline = true, header_image = "https://cdn.akamai.steamstatic.com/steam/apps/1167450/header.jpg" });
            _assets.Add(new GameAsset { appId = "2124490", name = "Elden Ring: Shadow of the Erdtree", size = "100.9 GB", status = "DISCOVERED", isOnline = false, header_image = "https://cdn.akamai.steamstatic.com/steam/apps/2124490/header.jpg" });
            _assets.Add(new GameAsset { appId = "2054970", name = "Dragon's Dogma 2", size = "65.0 GB", status = "DISCOVERED", isOnline = true, header_image = "https://cdn.akamai.steamstatic.com/steam/apps/2054970/header.jpg" });
            _assets.Add(new GameAsset { appId = "230410", name = "Warframe", size = "52.1 GB", status = "VAULTED", isOnline = true, header_image = "https://cdn.akamai.steamstatic.com/steam/apps/230410/header.jpg" });
            _assets.Add(new GameAsset { appId = "252490", name = "Rust", size = "24.8 GB", status = "VAULTED", isOnline = true, header_image = "https://cdn.akamai.steamstatic.com/steam/apps/252490/header.jpg" });

            // Persistence
            File.WriteAllText(VaultFile, JsonConvert.SerializeObject(_assets, Formatting.Indented));
            Console.WriteLine($"[VAULT] Initialized with {_assets.Count} assets. Online Hub Ready.");
        }

        public List<GameAsset> GetAssets()
        {
            return _assets;
        }

        public void UpdateAssetStatus(string appId, string status)
        {
            var asset = _assets.Find(a => a.appId == appId);
            if (asset != null)
            {
                asset.status = status;
                File.WriteAllText(VaultFile, JsonConvert.SerializeObject(_assets, Formatting.Indented));
            }
        }

        // --- ShowOnlineHub: Filters for Online Assets Only ---
        public void ShowOnlineHub(FlowLayoutPanel flowPanel, Action<string, string> onAssetSelected = null)
        {
            var onlineAssets = GetOnlineAssets();
            PopulateVaultUI(flowPanel, onlineAssets, onAssetSelected);
        }

        public List<GameAsset> GetOnlineAssets()
        {
            return _assets.FindAll(a => a.isOnline);
        }

        // --- SearchVault: Integrated Search within Context (Cite: 1, 17) ---
        public void SearchVault(FlowLayoutPanel flowPanel, string query, bool onlineOnly, Action<string, string> onAssetSelected = null)
        {
            var results = _assets.FindAll(a => 
                (a.name.ToLower().Contains(query.ToLower()) || a.appId.Contains(query)) &&
                (!onlineOnly || a.isOnline)
            );
            PopulateVaultUI(flowPanel, results, onAssetSelected);
        }

        // --- PopulateVaultUI: Core Rendering with Visual Cues and Layout Fixes ---
        public void PopulateVaultUI(FlowLayoutPanel flowPanel, List<GameAsset> targetList = null, Action<string, string> onAssetSelected = null)
        {
            var listToRender = targetList ?? _assets;
            
            flowPanel.SuspendLayout();
            flowPanel.Controls.Clear();
            flowPanel.AutoScroll = true; // Fix Layout Issues (Cite: 19)

            foreach (var asset in listToRender)
            {
                // Force Guna2Panel size to exactly 220, 140
                Guna2Panel card = new Guna2Panel
                {
                    Size = new Size(220, 140),
                    FillColor = Color.FromArgb(18, 18, 18),
                    BorderRadius = 12,
                    BorderThickness = asset.isOnline ? 2 : 1,
                    BorderColor = asset.isOnline ? Color.SpringGreen : Color.FromArgb(45, 45, 45), // Cite: 13, 16
                    Margin = new Padding(12),
                    Cursor = Cursors.Hand
                };

                // Online Status Circle (Visual Cue)
                if (asset.isOnline)
                {
                    Guna2CirclePictureBox statusCircle = new Guna2CirclePictureBox
                    {
                        Size = new Size(8, 8),
                        Location = new Point(205, 7),
                        FillColor = Color.SpringGreen,
                        BackColor = Color.Transparent
                    };
                    card.Controls.Add(statusCircle);
                }

                // Header Image
                PictureBox pb = new PictureBox
                {
                    ImageLocation = asset.header_image,
                    SizeMode = PictureBoxSizeMode.StretchImage,
                    Size = new Size(200, 80),
                    Location = new Point(10, 10),
                    BackColor = Color.Black
                };
                card.Controls.Add(pb);

                // Game Name
                Label lblName = new Label
                {
                    Text = asset.name,
                    ForeColor = Color.White,
                    Font = new Font("Segoe UI", 9, FontStyle.Bold),
                    Location = new Point(10, 95),
                    Size = new Size(200, 20),
                    TextAlign = ContentAlignment.MiddleLeft
                };
                card.Controls.Add(lblName);

                // Status & Size
                Color statusColor = asset.status == "VAULTED" ? Color.Cyan : Color.Orange;
                Label lblStatus = new Label
                {
                    Text = $"{asset.status} | {asset.size}",
                    ForeColor = statusColor,
                    Font = new Font("Consolas", 8, FontStyle.Bold),
                    Location = new Point(10, 115),
                    Size = new Size(200, 15)
                };
                card.Controls.Add(lblStatus);

                // Direct Bypass Sync & Manifest Preparation
                card.Click += (s, e) => {
                    GlobalSyncEngine.ActiveAppID = asset.appId;
                    ACFGenerator.Prefill(asset.appId, asset.name);
                    
                    // Trigger UI Update (Force AppID Box)
                    onAssetSelected?.Invoke(asset.appId, asset.name);
                    
                    Console.WriteLine($"[ONLINE_HUB] AppID {asset.appId} linked to Bypass Tunnel.");
                };

                flowPanel.Controls.Add(card);
                
                // Force UI Draw to prevent width(-1) errors
                card.Refresh();
                Application.DoEvents();
            }

            flowPanel.ResumeLayout();
            flowPanel.Refresh();
        }
    }
}
