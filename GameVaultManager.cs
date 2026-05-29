using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json;
using System.Windows.Forms;
using System.Drawing;

namespace Terminal2099.Core
{
    public class GameAsset
    {
        public string id { get; set; }
        public string appId { get; set; }
        public string name { get; set; }
        public string size { get; set; }
        public string status { get; set; }
        public string header_image { get; set; }
    }

    public class GameVaultManager
    {
        private const string VaultPath = "game_vault.json";

        // --- Data Re-Architect: Unified DB Merger ---
        public void RebuildVault()
        {
            // Group A: Existing 'VAULTED'
            var groupA = new List<GameAsset>
            {
                new GameAsset { id = "1593500", appId = "1593500", name = "God of War", size = "68.4 GB", status = "VAULTED", header_image = "https://cdn.akamai.steamstatic.com/steam/apps/1593500/header.jpg" },
                new GameAsset { id = "230410", appId = "230410", name = "Warframe", size = "52.1 GB", status = "VAULTED", header_image = "https://cdn.akamai.steamstatic.com/steam/apps/230410/header.jpg" },
                new GameAsset { id = "252490", appId = "252490", name = "Rust", size = "24.8 GB", status = "VAULTED", header_image = "https://cdn.akamai.steamstatic.com/steam/apps/252490/header.jpg" },
                new GameAsset { id = "413150", appId = "413150", name = "Stardew Valley", size = "0.6 GB", status = "VAULTED", header_image = "https://cdn.akamai.steamstatic.com/steam/apps/413150/header.jpg" }
            };

            // Group B: New 'DISCOVERED'
            var groupB = new List<GameAsset>
            {
                new GameAsset { id = "1167450", appId = "1167450", name = "ARC Raiders", size = "45.0 GB", status = "DISCOVERED", header_image = "https://cdn.akamai.steamstatic.com/steam/apps/1167450/header.jpg" },
                new GameAsset { id = "2054970", appId = "2054970", name = "Dragon's Dogma 2", size = "65.0 GB", status = "DISCOVERED", header_image = "https://cdn.akamai.steamstatic.com/steam/apps/2054970/header.jpg" },
                new GameAsset { id = "2124490", appId = "2124490", name = "Elden Ring: Shadow of the Erdtree", size = "16.0 GB", status = "DISCOVERED", header_image = "https://cdn.akamai.steamstatic.com/steam/apps/2124490/header.jpg" }
            }

            var unifiedList = groupA.Concat(groupB).ToList();
            File.WriteAllText(VaultPath, JsonConvert.SerializeObject(unifiedList, Formatting.Indented));
        }

        // --- Unified Render Fix: Hard-Coded Dimensions (220x140) ---
        public void PopulateAssetVault(FlowLayoutPanel panel, List<GameAsset> assets)
        {
            panel.Controls.Clear();
            panel.AutoScroll = true;

            foreach (var asset in assets)
            {
                // Force Dimensions to 220x140 to stop render errors
                Panel card = new Panel
                {
                    Width = 220,
                    Height = 140,
                    BackColor = Color.FromArgb(15, 15, 15),
                    Margin = new Padding(10),
                    BorderStyle = BorderStyle.FixedSingle
                };

                // Visual Status Indicator
                Color statusColor = asset.status == "VAULTED" ? Color.Cyan : Color.Orange;
                
                Label lblName = new Label { 
                    Text = asset.name, 
                    ForeColor = Color.White, 
                    Dock = DockStyle.Top, 
                    Height = 30, 
                    TextAlign = ContentAlignment.MiddleCenter,
                    Font = new Font("Segoe UI", 9, FontStyle.Bold)
                };

                Label lblStatus = new Label { 
                    Text = asset.status, 
                    ForeColor = statusColor, 
                    Dock = DockStyle.Bottom, 
                    Height = 20, 
                    TextAlign = ContentAlignment.MiddleCenter,
                    Font = new Font("Consolas", 8, FontStyle.Bold)
                };

                // --- Direct Bypass Sync ---
                card.Click += (s, e) => {
                    // Populate ACF Generator & Network Bridge
                    BypassEngine.ActiveAppID = asset.appId;
                    ACFGenerator.Prefill(asset.appId, asset.name);
                    Console.WriteLine($"[BYPASS] AppID {asset.appId} linked for tunnel verification.");
                };

                card.Controls.Add(lblStatus);
                card.Controls.Add(lblName);
                panel.Controls.Add(card);
            }
        }
    }
}
