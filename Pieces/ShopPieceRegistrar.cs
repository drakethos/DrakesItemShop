using DrakesItemShop.Data;
using DrakesForge.Runtime;

namespace DrakesItemShop.Pieces;

internal static class ShopPieceRegistrar
{
    private static bool _categoryRegistered;

    public static void EnsureHammerCategory()
    {
        if (_categoryRegistered)
            return;

        ForgeContent.AddPieceCategory(ShopPieceCategories.DrakeShop, "$" + ShopPieceCategories.DrakeShopLocalizationKey);
        _categoryRegistered = true;
        ItemShopPlugin.LogSource?.LogInfo($"Hammer category registered: {ShopPieceCategories.DrakeShop}");
    }

    public static void RegisterAll()
    {
        EnsureHammerCategory();
        DisplayCasePiece.RegisterAll();
        ItemRackPiece.RegisterAll();
        Mail.MailboxPiece.RegisterAll();
        Mats.MatPiece.Register();
        Mail.PostWallPiece.RegisterAll();
        OpenCrate.OpenCratePiece.RegisterAll();
        Storefront.StorefrontPieces.RegisterAll();
        Vending.VendingPiece.RegisterAll();
        Apron.ApronItem.Register();
        Trade.TradeSession.Completed -= Storefront.TradeCounterBehaviour.OnTradeCompleted;
        Trade.TradeSession.Completed += Storefront.TradeCounterBehaviour.OnTradeCompleted;
    }

    public static bool IsDrakeShopPiece(string? prefabName)
    {
        if (string.IsNullOrEmpty(prefabName))
            return false;

        return prefabName == ShopPieceNames.DisplayCase ||
               prefabName == ShopPieceNames.DisplayCaseSmall ||
               prefabName == ShopPieceNames.DisplayMat ||
               prefabName == ShopPieceNames.DisplayMatSmall ||
               prefabName == ShopPieceNames.DisplayMatWolf ||
               prefabName == ShopPieceNames.DisplayMatLox ||
               prefabName == ShopPieceNames.DisplayMatWolfSmall ||
               prefabName == ShopPieceNames.DisplayMatLoxSmall ||
               Mail.MailboxPiece.IsMailbox(prefabName) ||
               Mats.MatPiece.IsMat(prefabName) ||
               Mail.PostWallPiece.IsPostWall(prefabName) ||
               OpenCrate.OpenCratePiece.IsOpenCrate(prefabName) ||
               Storefront.StorefrontPieces.IsStorefrontPiece(prefabName) ||
               Vending.VendingPiece.IsVending(prefabName) ||
               System.Array.Exists(ItemRackPiece.Variants, v => v.Name == prefabName);
    }
}
