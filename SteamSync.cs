using System;
using System.Collections.Generic;
using System.IO;
using System.Net.Http;
using System.Threading.Tasks;
using Newtonsoft.Json;
using System.Linq;

namespace Terminal2099.Core
{
    public class SteamAsset
    {
        public string id { get; set; }
        public string appId { get; set; }
        public string name { get; set; }
        public string header_image { get; set; }
        public string size { get; set; } = "DYNAMIC GB";
        public string status { get; set; } = "Ready";
        public string price { get; set; } = "TBD";
    }

    public class SteamSyncEngine
    {
        private const string StoragePath = "Terminal_Core.json";
        private static readonly HttpClient client = new HttpClient();

        public async Task SyncGlobalAssetsAsync()
        {
            try
            {
                // 1. Fetch Featured Categories (New Releases & Coming Soon)
                string url = "https://store.steampowered.com/api/featuredcategories/";
                var response = await client.GetStringAsync(url);
                dynamic data = JsonConvert.DeserializeObject(response);

                var allFeatured = new List<dynamic>();
                if (data.new_releases != null && data.new_releases.items != null)
                    allFeatured.AddRange(data.new_releases.items);
                if (data.coming_soon != null && data.coming_soon.items != null)
                    allFeatured.AddRange(data.coming_soon.items);

                // 2. Load Existing Vault
                List<SteamAsset> vault = new List<SteamAsset>();
                if (File.Exists(StoragePath))
                {
                    string json = File.ReadAllText(StoragePath);
                    vault = JsonConvert.DeserializeObject<List<SteamAsset>>(json) ?? new List<SteamAsset>();
                }

                int added = 0;
                int updated = 0;

                // 3. Batch Injection Logic
                foreach (var item in allFeatured)
                {
                    string appId = item.id.ToString();
                    var existing = vault.FirstOrDefault(a => a.appId == appId);

                    var asset = new SteamAsset
                    {
                        id = appId,
                        appId = appId,
                        name = item.name.ToString(),
                        header_image = item.header_image.ToString(),
                        price = item.final_price != null ? (Convert.ToDouble(item.final_price) / 100).ToString("F2") : "TBD"
                    };

                    if (existing != null)
                    {
                        // Update existing entry
                        existing.name = asset.name;
                        existing.header_image = asset.header_image;
                        existing.price = asset.price;
                        updated++;
                    }
                    else
                    {
                        // Add new entry
                        vault.Add(asset);
                        added++;
                    }
                }

                // 4. Smart JSON Storage
                File.WriteAllText(StoragePath, JsonConvert.SerializeObject(vault, Formatting.Indented));
                
                Console.WriteLine($"[SYNC] Global Sync Complete. Added: {added}, Updated: {updated}");
            }
            catch (Exception ex)
            {
                Console.WriteLine($"[ERROR] Global Sync Engine Failure: {ex.Message}");
            }
        }
    }
}
