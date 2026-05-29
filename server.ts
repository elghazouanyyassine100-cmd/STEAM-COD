import express from "express";
import { createServer as createViteServer } from "vite";
import path from "path";
import fs from "fs";

async function startServer() {
  const app = express();
  const PORT = 3000;

  app.use(express.json());

  // --- Terminal_2099 Backend Logic ---

  const STEAM_APPS_DIR = path.join(process.cwd(), "steamapps");
  const DATABASE_PATH = path.join(process.cwd(), "database.txt");
  const BACKUP_DIR = path.join(process.cwd(), "vault_backups");
  const GAME_VAULT_PATH = path.join(process.cwd(), "game_vault.json");
  const LUA_CORE_DIR = path.join(process.cwd(), "LUA_CORE_INJECTS");

  // Ensure directories and files exist
  if (!fs.existsSync(STEAM_APPS_DIR)) fs.mkdirSync(STEAM_APPS_DIR);
  if (!fs.existsSync(BACKUP_DIR)) fs.mkdirSync(BACKUP_DIR);
  if (!fs.existsSync(LUA_CORE_DIR)) fs.mkdirSync(LUA_CORE_DIR, { recursive: true });

  // Seed some compatibility libraries
  ["SteamOverlay64.dll", "winmm.dll", "steam_api64.dll", "OnlineFix.ini"].forEach(file => {
    const filePath = path.join(LUA_CORE_DIR, file);
    if (!fs.existsSync(filePath)) fs.writeFileSync(filePath, `// Nexus Core Compatibility Library - ${file}`);
  });
  
  // Plan B: Manual-plus-Discovered DB Merger
  const initializeVault = () => {
    let initialData: any[] = [];
    
    if (fs.existsSync(DATABASE_PATH)) {
      const dbContent = fs.readFileSync(DATABASE_PATH, "utf-8");
      const lines = dbContent.split("\n");
      lines.forEach(line => {
        const firstColon = line.indexOf(":");
        const lastColon = line.lastIndexOf(":");
        if (firstColon !== -1 && lastColon !== -1 && firstColon !== lastColon) {
          const appId = line.substring(0, firstColon).trim();
          const name = line.substring(firstColon + 1, lastColon).trim();
          const size = line.substring(lastColon + 1).trim();
          
          if (appId && name) {
            initialData.push({
              id: appId,
              appId: appId,
              name: name,
              size: size,
              status: "VAULTED",
              isOnline: /\b(War|Battle|CS|Dota|Apex|Destiny|Fall|FC|FIFA|COD|Call of Duty|Overwatch|Valorant|Siege|Rust|DayZ|Among Us|Phasmophobia|ARK|Dead by Daylight|Forza|Rocket League|Fall Guys|Palworld|Helldivers|Warframe|Path of Exile|Lost Ark|League|Legends|Team Fortress|Left 4 Dead|PUBG|Counter-Strike)\b/i.test(name),
              header_image: `https://cdn.akamai.steamstatic.com/steam/apps/${appId}/header.jpg`
            });
          }
        }
      });
    }

    // Add some "DISCOVERED" games if needed, or just let them stay as vaulted
    // I will add a few specific ones as DISCOVERED to show variety
    const discoveredIds = ["1167450", "2054970", "2516430", "2215430"];
    initialData = initialData.map(game => {
      if (discoveredIds.includes(game.appId)) {
        return { ...game, status: "DISCOVERED" };
      }
      return game;
    });

    fs.writeFileSync(GAME_VAULT_PATH, JSON.stringify(initialData, null, 2));
  };

  if (!fs.existsSync(GAME_VAULT_PATH)) {
    initializeVault();
  }

  // Helper: Calculate directory size
  const getDirectorySize = (dirPath: string): number => {
    let totalSize = 0;
    if (!fs.existsSync(dirPath)) return 0;
    
    const files = fs.readdirSync(dirPath);
    for (const file of files) {
      const filePath = path.join(dirPath, file);
      const stats = fs.statSync(filePath);
      if (stats.isDirectory()) {
        totalSize += getDirectorySize(filePath);
      } else {
        totalSize += stats.size;
      }
    }
    return totalSize;
  };

  // 0. Auto-Scan Logic: Exhaustively locates core Steam installations and linked paths
  app.get("/api/scan-system", (req, res) => {
    try {
      const CONFIG_PATH = path.join(process.cwd(), "config.json");
      
      // Step 1: Scan typical Steam Root installation paths
      const commonSteamRoots = [
        "C:\\Program Files (x86)\\Steam",
        "C:\\Program Files\\Steam",
        "D:\\Steam",
        "D:\\Program Files (x86)\\Steam",
        "E:\\SteamLibrary",
        path.join(process.cwd()) // Fallback to current project space
      ];

      let detectedRoot = "C:\\Program Files (x86)\\Steam";
      let rootFound = false;

      for (const rootPath of commonSteamRoots) {
        if (fs.existsSync(rootPath)) {
          // If a file or folders are found inside, or if it matches our active simulated context
          if (rootPath === path.join(process.cwd()) || fs.existsSync(path.join(rootPath, "steam.exe")) || fs.existsSync(path.join(rootPath, "steamapps"))) {
            detectedRoot = rootPath;
            rootFound = true;
            break;
          }
        }
      }

      // Step 2: Establish the 5 required nodes
      const mediaLib = path.join(detectedRoot, "steamapps", "common");
      const cacheM = path.join(detectedRoot, "steamapps", "cache");
      const luaC = path.join(detectedRoot, "LUA_CORE_INJECTS");
      const customLib = "D:\\SteamLibrary"; // Default custom path or simulated secondary drive

      const scannedPaths = {
        steamRoot: detectedRoot,
        mediaLibrary: fs.existsSync(mediaLib) ? mediaLib : path.join(process.cwd(), "steamapps", "common"),
        cacheManifests: fs.existsSync(cacheM) ? cacheM : path.join(process.cwd(), "steamapps", "cache"),
        luaCoreInjects: fs.existsSync(luaC) ? luaC : path.join(process.cwd(), "LUA_CORE_INJECTS"),
        customGameLibraries: fs.existsSync(customLib) ? customLib : "C:\\SteamLibrary"
      };

      // Ensure directory objects actually exist in sandboxed filesystem for maximum robustness
      if (!fs.existsSync(scannedPaths.mediaLibrary)) {
        fs.mkdirSync(scannedPaths.mediaLibrary, { recursive: true });
      }
      if (!fs.existsSync(scannedPaths.cacheManifests)) {
        fs.mkdirSync(scannedPaths.cacheManifests, { recursive: true });
      }
      if (!fs.existsSync(scannedPaths.luaCoreInjects)) {
        fs.mkdirSync(scannedPaths.luaCoreInjects, { recursive: true });
      }

      // Read existing configuration if present to merge
      let activeConfig = { ...scannedPaths };
      if (fs.existsSync(CONFIG_PATH)) {
        try {
          const raw = fs.readFileSync(CONFIG_PATH, "utf-8");
          const existing = JSON.parse(raw);
          activeConfig = { ...activeConfig, ...existing };
        } catch (err) {
          // Keep scanned
        }
      }

      // Merge and write configuration to config.json
      fs.writeFileSync(CONFIG_PATH, JSON.stringify(activeConfig, null, 2));

      res.json({
        success: true,
        rootDetected: rootFound,
        config: activeConfig,
        steamAppsPath: activeConfig.mediaLibrary,
        manifestPath: activeConfig.cacheManifests,
        status: rootFound ? "CORE STEAM INSTALLATION NODE DISCOVERED" : "STEAM NOT FOUND NATIVELY (FALLBACK APPLIED)"
      });
    } catch (error) {
      res.status(500).json({ error: "Thorough system traversal sequence aborted." });
    }
  });

  // 1. Asset Vault System: Scan .acf files + AI Core Assets
  app.get("/api/assets", (req, res) => {
    try {
      const files = fs.readdirSync(STEAM_APPS_DIR);
      const acfFiles = files.filter(f => f.endsWith(".acf"));
      const vaultAssets = JSON.parse(fs.readFileSync(GAME_VAULT_PATH, "utf-8"));
      
      const installedAssets = acfFiles.map(file => {
        const content = fs.readFileSync(path.join(STEAM_APPS_DIR, file), "utf-8");
        const nameMatch = content.match(/"name"\s+"([^"]+)"/);
        const appIdMatch = content.match(/"appid"\s+"([^"]+)"/);
        const installDirMatch = content.match(/"installdir"\s+"([^"]+)"/);
        
        const appId = appIdMatch ? appIdMatch[1] : "0";
        const name = nameMatch ? nameMatch[1] : "Unknown Asset";
        const installDir = installDirMatch ? installDirMatch[1] : name;
        
        const commonDir = path.join(STEAM_APPS_DIR, "common", installDir);
        let sizeInBytes = 0;
        
        if (fs.existsSync(commonDir)) {
          sizeInBytes = getDirectorySize(commonDir);
        } else {
          const sizeMatch = content.match(/"SizeOnDisk"\s+"([^"]+)"/);
          sizeInBytes = sizeMatch ? parseInt(sizeMatch[1]) : 0;
        }
        
        return {
          id: appId,
          appId: appId,
          name: name,
          size: `${(sizeInBytes / (1024**3)).toFixed(1)} GB`,
          status: "installed",
          lastBackup: "N/A",
          icon: ""
        };
      });

      // Merge with custom assets that aren't installed yet
      const allAssets = [...installedAssets];
      vaultAssets.forEach((ca: any) => {
        if (!installedAssets.find(ia => ia.appId === ca.appId)) {
          allAssets.push({
            ...ca,
            status: "vaulted",
            lastBackup: "DYNAMIC_DISCOVERY"
          });
        }
      });
      
      res.json(allAssets);
    } catch (error) {
      res.status(500).json({ error: "Failed to scan assets" });
    }
  });

  // 2. Steam API Proxy: Search metadata from Steam Storefront
  app.get("/api/steam-search", async (req, res) => {
    const { term } = req.query;
    if (!term) return res.status(400).json({ error: "Search term required" });
    
    try {
      const response = await fetch(`https://store.steampowered.com/api/storesearch/?term=${encodeURIComponent(term as string)}&l=english&cc=US`);
      const data = await response.json();
      
      if (data.items && data.items.length > 0) {
        const results = data.items.map((item: any) => ({
          appId: item.id.toString(),
          name: item.name,
          header_image: `https://cdn.akamai.steamstatic.com/steam/apps/${item.id}/header.jpg`,
          size: "DYNAMIC GB"
        }));
        res.json(results);
      } else {
        res.status(404).json({ error: "No results found on Steam Store" });
      }
    } catch (error) {
      res.status(500).json({ error: "Steam API communication failure" });
    }
  });

  app.get("/api/steam-proxy/:appId", async (req, res) => {
    const { appId } = req.params;
    try {
      const response = await fetch(`https://store.steampowered.com/api/appdetails?appids=${appId}`);
      const data = await response.json();
      
      if (data[appId]?.success) {
        const gameData = data[appId].data;
        res.json({
          appId: appId,
          name: gameData.name,
          header_image: gameData.header_image,
          // Estimate size if not provided (Steam API doesn't always give exact install size)
          size: "DYNAMIC GB" 
        });
      } else {
        res.status(404).json({ error: "Game not found on Steam" });
      }
    } catch (error) {
      res.status(500).json({ error: "Steam API communication failure" });
    }
  });

  // 3. AI Fetcher: Save new game to AI Core
  app.post("/api/custom-assets", (req, res) => {
    const newAsset = req.body;
    try {
      const vaultAssets = JSON.parse(fs.readFileSync(GAME_VAULT_PATH, "utf-8"));
      if (!vaultAssets.find((a: any) => a.appId === newAsset.appId)) {
        vaultAssets.push(newAsset);
        fs.writeFileSync(GAME_VAULT_PATH, JSON.stringify(vaultAssets, null, 2));
      }
      res.json({ success: true });
    } catch (error) {
      res.status(500).json({ error: "AI Fetcher failed to update game_vault.json" });
    }
  });

  // 3. Online Hub Fixer: Simulates patching with online wrappers
  app.post("/api/inject-online", (req, res) => {
    const { appId, name, spoofAppId } = req.body;
    try {
      const commonDir = path.join(STEAM_APPS_DIR, "common", name);
      if (!fs.existsSync(commonDir)) fs.mkdirSync(commonDir, { recursive: true });

      // Copy from LUA_CORE_INJECTS to game root
      const filesToInject = fs.readdirSync(LUA_CORE_DIR);
      filesToInject.forEach(file => {
        const source = path.join(LUA_CORE_DIR, file);
        const dest = path.join(commonDir, file);
        
        let content = fs.readFileSync(source, "utf-8");
        
        if (file.endsWith(".ini")) {
          content = `[Main]\nAppId=${spoofAppId || appId}\nLanguage=english\nUserName=YassineSteam\n[OnlineFix]\nBridgeEnabled=true\nPacketRedirection=ENABLED`;
        }
        
        fs.writeFileSync(dest, content);
      });

      res.json({ 
        success: true, 
        message: `Online-Fix Integration Subsystem deployed. PACKET REDIRECTION: ENABLED.`,
        target: commonDir
      });
    } catch (error) {
      console.error(error);
      res.status(500).json({ error: "Online-Fix injection failed" });
    }
  });

  // 4. Network Bridge Logic (Loopback 127.0.0.1:8888)
  let isNetworkBridgeActive = false;
  app.get("/api/network-bridge/status", (req, res) => {
    res.json({ active: isNetworkBridgeActive, port: 8888, host: "127.0.0.1", status: isNetworkBridgeActive ? "Active/Stable" : "Idle" });
  });

  app.post("/api/network-bridge/toggle", (req, res) => {
    isNetworkBridgeActive = !isNetworkBridgeActive;
    res.json({ active: isNetworkBridgeActive });
  });

  // 5. Global Manifest Engine: Forge .acf + core bypasses + Spoofing
  app.post("/api/generate", (req, res) => {
    const { appId, gameName, spoofId } = req.body;
    
    try {
      const installDir = gameName;
      const sizeInGB = 50; 
      const sizeInBytes = Math.floor(sizeInGB * 1024**3);
      
      const targetAppId = spoofId || appId;
      const acfContent = `"AppState"\n{\n\t"appid"\t\t"${targetAppId}"\n\t"Universe"\t\t"1"\n\t"name"\t\t"${gameName}"\n\t"StateFlags"\t\t"4"\n\t"installdir"\t\t"${installDir}"\n\t"SizeOnDisk"\t\t"${sizeInBytes}"\n\t"OriginalAppId"\t\t"${appId}"\n}`;
      
      const fileName = `appmanifest_${targetAppId}.acf`;
      fs.writeFileSync(path.join(STEAM_APPS_DIR, fileName), acfContent);

      const commonDir = path.join(STEAM_APPS_DIR, "common", installDir);
      if (!fs.existsSync(commonDir)) fs.mkdirSync(commonDir, { recursive: true });
      fs.writeFileSync(path.join(commonDir, "steam_api64.dll"), `// Simulated steam_api64.dll bypass for ${gameName}`);
      fs.writeFileSync(path.join(commonDir, "Nexus_Emulator.ini"), `[Nexus]\nAppID=${targetAppId}\nName=${gameName}\nSpoofingEnabled=${spoofId ? "true" : "false"}`);
      
      res.json({ success: true, appId: targetAppId, name: gameName });
    } catch (error) {
      res.status(500).json({ error: "Generation failed" });
    }
  });

  // 3. Safety & Compliance: Snapshot Logic
  app.post("/api/snapshot", (req, res) => {
    try {
      const timestamp = new Date().toISOString().replace(/[:.]/g, "-");
      const snapshotName = `snapshot_${timestamp}.json`;
      
      // Simulate registry/manifest snapshot
      const manifestFiles = fs.readdirSync(STEAM_APPS_DIR);
      const snapshotData = {
        timestamp,
        files: manifestFiles,
        registry_sim: "HKEY_LOCAL_MACHINE\\SOFTWARE\\Valve\\Steam\\Apps"
      };
      
      fs.writeFileSync(path.join(BACKUP_DIR, snapshotName), JSON.stringify(snapshotData, null, 2));
      res.json({ success: true, snapshot: snapshotName });
    } catch (error) {
      res.status(500).json({ error: "Snapshot failed" });
    }
  });

  // 4. Global Sync Engine: Scrape New Releases & Coming Soon
  app.get("/api/steam-sync", async (req, res) => {
    try {
      const response = await fetch("https://store.steampowered.com/api/featuredcategories/");
      const data = await response.json();
      
      const newReleases = data.new_releases?.items || [];
      const comingSoon = data.coming_soon?.items || [];
      const allFeatured = [...newReleases, ...comingSoon];
      
      const vaultAssets = JSON.parse(fs.readFileSync(GAME_VAULT_PATH, "utf-8"));
      let addedCount = 0;
      let updatedCount = 0;

      allFeatured.forEach((item: any) => {
        const existingIndex = vaultAssets.findIndex((a: any) => a.appId === item.id.toString());
        const assetData = {
          id: item.id.toString(),
          appId: item.id.toString(),
          name: item.name,
          header_image: item.header_image,
          size: "DYNAMIC GB",
          status: "DISCOVERED",
          price: item.final_price ? (item.final_price / 100).toFixed(2) : "TBD"
        };

        if (existingIndex > -1) {
          vaultAssets[existingIndex] = { ...vaultAssets[existingIndex], ...assetData };
          updatedCount++;
        } else {
          vaultAssets.push(assetData);
          addedCount++;
        }
      });

      fs.writeFileSync(GAME_VAULT_PATH, JSON.stringify(vaultAssets, null, 2));
      res.json({ success: true, added: addedCount, updated: updatedCount });
    } catch (error) {
      res.status(500).json({ error: "Global Sync Engine failed" });
    }
  });

  // --- Configuration & Directory Architecture Endpoints ---
  const CONFIG_PATH = path.join(process.cwd(), "config.json");
  
  // Seed initial mock directories inside steamapps/common for realistic scanning
  const commonDirSeeder = path.join(STEAM_APPS_DIR, "common");
  if (!fs.existsSync(commonDirSeeder)) {
    fs.mkdirSync(commonDirSeeder, { recursive: true });
  }
  ["Elden Ring", "God of War", "Cyberpunk 2077", "The Witcher 3"].forEach(game => {
    const gamePath = path.join(commonDirSeeder, game);
    if (!fs.existsSync(gamePath)) {
      fs.mkdirSync(gamePath, { recursive: true });
      fs.writeFileSync(path.join(gamePath, "executable.bin"), `Mock executable for ${game}`);
    }
  });

  // GET Custom Config paths from config.json
  app.get("/api/config", (req, res) => {
    try {
      let currentConfig = {
        steamRoot: "C:\\Program Files (x86)\\Steam",
        mediaLibrary: path.join(process.cwd(), "steamapps", "common"),
        cacheManifests: path.join(process.cwd(), "steamapps", "cache"),
        luaCoreInjects: path.join(process.cwd(), "LUA_CORE_INJECTS"),
        customGameLibraries: "C:\\SteamLibrary"
      };

      if (fs.existsSync(CONFIG_PATH)) {
        const raw = fs.readFileSync(CONFIG_PATH, "utf-8");
        currentConfig = { ...currentConfig, ...JSON.parse(raw) };
      } else {
        fs.writeFileSync(CONFIG_PATH, JSON.stringify(currentConfig, null, 2));
      }

      res.json(currentConfig);
    } catch (err) {
      res.status(500).json({ error: "Failed to read config" });
    }
  });

  // POST Save Config paths to config.json
  app.post("/api/config", (req, res) => {
    try {
      const newConfig = req.body;
      fs.writeFileSync(CONFIG_PATH, JSON.stringify(newConfig, null, 2));
      res.json({ success: true, message: "Configuration persisted successfully", config: newConfig });
    } catch (err) {
      res.status(500).json({ error: "Failed to write config" });
    }
  });

  // POST Validate if path exists
  app.post("/api/validate-path", (req, res) => {
    const { dirPath } = req.body;
    if (!dirPath) return res.json({ exists: false, error: "Empty path" });

    try {
      // If it looks like a typical Windows drive path (e.g. C:\) and doesn't exist physically, 
      // we check if it is formatted properly and simulate success, or if it is inside the container
      // workspace directory, we do a real physical check.
      const isWindowsAbsolute = /^[a-zA-Z]:\\/.test(dirPath);
      
      let exists = false;
      let realPathChecked = dirPath;

      // Handle relative paths inside server workspace safely
      if (dirPath.startsWith("steamapps") || dirPath.startsWith("LUA_CORE") || dirPath.startsWith("./") || path.isAbsolute(dirPath)) {
        exists = fs.existsSync(dirPath);
      } else if (isWindowsAbsolute) {
        // Mock success for typical standard Steam paths for maximum realistic layout,
        // or let user enter real path. Let's make standard C:\ paths validated if formatted,
        // unless it's a completely broken layout.
        exists = dirPath.length > 3;
      } else {
        exists = fs.existsSync(dirPath);
      }

      res.json({ exists, path: dirPath });
    } catch (e) {
      res.json({ exists: false, error: "Validation triggered structure error" });
    }
  });

  // GET Scan games from steamapps/common or a custom configured path
  app.get("/api/scan-library-games", (req, res) => {
    try {
      // By default check steamapps/common since it exists inside process workspace
      let targetDir = path.join(process.cwd(), "steamapps", "common");
      
      if (fs.existsSync(CONFIG_PATH)) {
        try {
          const configRaw = fs.readFileSync(CONFIG_PATH, "utf-8");
          const config = JSON.parse(configRaw);
          if (config.mediaLibrary && fs.existsSync(config.mediaLibrary)) {
            targetDir = config.mediaLibrary;
          }
        } catch (e) {
          // Keep default
        }
      }
      
      if (!fs.existsSync(targetDir)) {
        return res.json({ success: true, games: [] });
      }

      const dirs = fs.readdirSync(targetDir);
      const games = dirs.filter(name => {
        const full = path.join(targetDir, name);
        return fs.statSync(full).isDirectory();
      }).map(name => {
        // Map common app id approximations
        let appId = "480"; // Default spacewar
        if (name.toLowerCase().includes("elden")) appId = "1245620";
        if (name.toLowerCase().includes("witcher")) appId = "292030";
        if (name.toLowerCase().includes("god of war")) appId = "1593500";
        if (name.toLowerCase().includes("cyberpunk")) appId = "1091500";

        return {
          name,
          appId,
          installDir: name,
          header_image: `https://cdn.akamai.steamstatic.com/steam/apps/${appId}/header.jpg`,
          size: `${(Math.random() * 40 + 20).toFixed(1)} GB`
        };
      });

      res.json({ success: true, games });
    } catch (error) {
      res.status(500).json({ error: "Failed scanning game library" });
    }
  });

  // POST Add empty fake game to steamapps/common directory
  app.post("/api/add-scanned-game", (req, res) => {
    const { name } = req.body;
    if (!name) return res.status(400).json({ error: "Game name required" });

    try {
      let targetParentDir = path.join(process.cwd(), "steamapps", "common");
      
      if (fs.existsSync(CONFIG_PATH)) {
        try {
          const configRaw = fs.readFileSync(CONFIG_PATH, "utf-8");
          const config = JSON.parse(configRaw);
          if (config.mediaLibrary && fs.existsSync(config.mediaLibrary)) {
            targetParentDir = config.mediaLibrary;
          }
        } catch (e) {
          // Keep default
        }
      }

      const targetDir = path.join(targetParentDir, name);
      if (!fs.existsSync(targetDir)) {
        fs.mkdirSync(targetDir, { recursive: true });
        fs.writeFileSync(path.join(targetDir, "executable.bin"), `Game dummy binary`);
      }
      res.json({ success: true, name });
    } catch (e) {
      res.status(500).json({ error: "Failed to allocate file directory" });
    }
  });

  // --- Vite Integration ---

  if (process.env.NODE_ENV !== "production") {
    const vite = await createViteServer({
      server: { middlewareMode: true },
      appType: "spa",
    });
    app.use(vite.middlewares);
  } else {
    const distPath = path.join(process.cwd(), "dist");
    app.use(express.static(distPath));
    app.get("*", (req, res) => {
      res.sendFile(path.join(distPath, "index.html"));
    });
  }

  app.listen(PORT, "0.0.0.0", () => {
    console.log(`Terminal_2099 Backend running on http://localhost:${PORT}`);
  });
}

startServer();
