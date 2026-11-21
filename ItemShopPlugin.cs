using BepInEx;
using BepInEx.Logging;
using DrakesItemShop.Config;
using DrakesItemShop.Localization;
using DrakesItemShop.Patches;
using DrakesItemShop.Pieces;
using DrakeModsLibs;
using HarmonyLib;
using Jotunn;
using Jotunn.Managers;

namespace DrakesItemShop;

[BepInPlugin(GUID, ModName, Version)]
[BepInDependency(Main.ModGuid)]
[BepInDependency(CustomizeLibsPlugin.GUID, BepInDependency.DependencyFlags.HardDependency)]
public partial class ItemShopPlugin : BaseUnityPlugin
{
    public static ItemShopPlugin? Instance { get; private set; }
    internal static ManualLogSource LogSource { get; private set; } = null!;

    private readonly Harmony _harmony = new("drakesmod.DrakesItemShop");

    private void Awake()
    {
        Instance = this;
        LogSource = Logger;
        // BepInEx rewrites the whole .cfg on every Bind by default: batch them into one save.
        var saveOnSet = Config.SaveOnConfigSet;
        Config.SaveOnConfigSet = false;
        try { ItemShopConfig.Bind(Config, Logger); }
        finally { Config.SaveOnConfigSet = saveOnSet; }
        Config.Save();
        ItemShopLocalization.Init();
        // Defensive host: patch classes are applied one by one, runtime errors are attributed to the mod that
        // threw them, and BepInEx/DrakeMods-compat-report.txt lists which other mods touch the same methods.
        var guard = Defense.ModGuard.Create(ModName, GUID, Version, typeof(ItemShopPlugin).Assembly, _harmony, Logger);
        guard.ReportTo = "the mod's Hexium page (https://valheim.hexium.gg/mods/DrakeMods/DrakesItemShop, Threads tab) or drakethos@gmail.com";
        guard.PatchAll();
        guard.Try("piece build gate patch", () => PieceBuildGatePatch.TryApply(_harmony, Logger));
        guard.Arm();
        PrefabManager.OnVanillaPrefabsAvailable += RegisterWhenPrefabsReady;
        Mail.MailboxMenuTab.Register();
        // Registration order is the tab order in the shared menu: Shop, Buy, Layout.
        Pricing.ShopMenuTab.Register();
        DisplayCard.ShopBuyTab.Register();
        Pieces.Layout.DisplayLayoutTab.Register();
        Logger.LogInfo($"{ModName} {Version} loaded.");
    }

    private void Update()
    {
        Trade.TradeKey.Update();
#if DEBUG
        Apron.ApronTuner.Tick();
#endif
        Pricing.PriceLedger.Poll();
        Pricing.ShopServer.Tick();
        Pricing.ShopState.TickPendingSaves();
    }

#if DEBUG
    private void OnGUI() => Apron.ApronTuner.Draw();
#endif

    private static void RegisterWhenPrefabsReady()
    {
        PrefabManager.OnVanillaPrefabsAvailable -= RegisterWhenPrefabsReady;
        ShopPieceRegistrar.RegisterAll();
    }
}
