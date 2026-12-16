using BepInEx;
using BepInEx.Logging;
using DrakesItemShop.Config;
using DrakesItemShop.Localization;
using DrakesItemShop.Patches;
using DrakesItemShop.Pieces;
using DrakeModsLibs;
using HarmonyLib;
using DrakesForge.Runtime;

namespace DrakesItemShop;

[BepInPlugin(GUID, ModName, Version)]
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
        _harmony.PatchAll();
        PieceBuildGatePatch.TryApply(_harmony, Logger);
        // Forge (compiled in) must make Valheim's assets loadable before its loader starts: from Awake.
        ForgeContent.Init();
        ForgeContent.PrefabsAvailable += RegisterWhenPrefabsReady;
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
        ForgeContent.PrefabsAvailable -= RegisterWhenPrefabsReady;
        ShopPieceRegistrar.RegisterAll();
    }
}
