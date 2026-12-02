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
// DrakeModsLibs is compiled into this mod. Soft: loads the Libs settings plugin (and an old standalone Libs) first.
[BepInDependency(CustomizeLibsPlugin.GUID, BepInDependency.DependencyFlags.SoftDependency)]
public partial class ItemShopPlugin : BaseUnityPlugin
{
    public static ItemShopPlugin? Instance { get; private set; }
    internal static ManualLogSource LogSource { get; private set; } = null!;

    private readonly Harmony _harmony = new("drakesmod.DrakesItemShop");

    private void Awake()
    {
        DrakeModsLibs.DrakeLibs.Attach(this);
        DrakeModsLibs.DrakeLibs.Use(DrakeModsLibs.LibsFeature.ItemDisplay | DrakeModsLibs.LibsFeature.ItemLook | DrakeModsLibs.LibsFeature.Stacks);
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
