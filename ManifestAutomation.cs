using System;
using System.IO;
using System.Windows.Forms;
using System.Drawing;
using System.Collections.Generic;

namespace Terminal2099.Core
{
    public class ManifestAutomation
    {
        private const string SteamAppsPath = "steamapps";
        private const string EmulatorPath = "Emulator";
        private const string BypassPath = "Bypass";
        private const string OnlineFixPath = "OnlineFix";

        public void ExecuteWorkflow(string appId, string gameName, Action<string, Color> log)
        {
            try
            {
                // Step 1: Generate .acf manifest
                string acfContent = GenerateAcfTemplate(appId, gameName);
                if (!Directory.Exists(SteamAppsPath)) Directory.CreateDirectory(SteamAppsPath);
                
                string acfFilePath = Path.Combine(SteamAppsPath, $"appmanifest_{appId}.acf");
                File.WriteAllText(acfFilePath, acfContent);
                log($"[MANIFEST] Generated appmanifest_{appId}.acf successfully.", Color.SpringGreen);

                // Step 1.1: Inject Bypass and Emulator files
                string gameDir = Path.Combine(SteamAppsPath, "common", gameName);
                if (!Directory.Exists(gameDir)) Directory.CreateDirectory(gameDir);

                InjectFiles(BypassPath, gameDir, log);
                InjectFiles(EmulatorPath, gameDir, log);

                // Step 2: Interactive Prompt
                DialogResult result = MessageBox.Show(
                    $"Manifest generated for {gameName}.\n\nDo you want to enable Online Hub features for this asset?",
                    "Online Hub Injection",
                    MessageBoxButtons.YesNo,
                    MessageBoxIcon.Question);

                // Step 3: Online Injection (If Yes)
                if (result == DialogResult.Yes)
                {
                    InjectFiles(OnlineFixPath, gameDir, log);
                    log($"[ONLINE] Online Fix wrappers injected into {gameName}.", Color.SpringGreen);
                }
                else
                {
                    log($"[SUCCESS] Offline Manifest generated for {gameName}.", Color.Cyan);
                }
            }
            catch (Exception ex)
            {
                log($"[ERROR] Automation failed: {ex.Message}", Color.Red);
            }
        }

        private void InjectFiles(string source, string dest, Action<string, Color> log)
        {
            if (!Directory.Exists(source))
            {
                log($"[WARNING] Source folder '{source}' missing. Skipping injection.", Color.Orange);
                return;
            }

            foreach (string file in Directory.GetFiles(source, "*.*", SearchOption.AllDirectories))
            {
                try
                {
                    string targetFile = file.Replace(source, dest);
                    Directory.CreateDirectory(Path.GetDirectoryName(targetFile));
                    File.Copy(file, targetFile, true);
                }
                catch (Exception ex)
                {
                    log($"[ERROR] Failed to copy {file}: {ex.Message}", Color.Red);
                }
            }
            log($"[FILES] Injected {source} core files.", Color.Cyan);
        }

        private string GenerateAcfTemplate(string appId, string name)
        {
            return $"\"AppState\"\n{{\n\t\"appid\"\t\"{appId}\"\n\t\"name\"\t\"{name}\"\n\t\"StateFlags\"\t\"4\"\n\t\"installdir\"\t\"{name}\"\n}}";
        }
    }
}
