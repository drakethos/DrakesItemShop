namespace DrakesItemShop.Apron;

/// <summary>
/// One apron you can make: its pattern and its recipe. The mesh, texture and icon come from Forge/Apron/make_apron.py, which
/// has the matching list of styles (colours, trim, studs) under the same prefab names.
/// </summary>
internal sealed class ApronStyle
{
    public string PrefabName = "";
    public string Name = "";
    public string Description = "";
    public string Cost = "";
    /// <summary>"full" (bib and knee-length skirt), "long" (the same, longer) or "waist" (no bib).</summary>
    public string Shape = "full";
}

internal static class ApronStyles
{
    internal static readonly ApronStyle[] All =
    {
        new()
        {
            PrefabName = "Drake_ShopApron", Name = "Shopkeeper's Apron",
            Description = "A linen apron with a leather belt and a loop for the neck. Worn over your armor; a shopkeeper carries a little more.",
            Cost = "LinenThread:6,LeatherScraps:4,BronzeNails:2",
        },
        new()
        {
            PrefabName = "Drake_ShopApronBlack", Name = "Black Apron",
            Description = "A charcoal linen apron with a pale stitched edge, for a shop that keeps its coal dust off its sleeves.",
            Cost = "LinenThread:6,LeatherScraps:4,Coal:2",
        },
        new()
        {
            PrefabName = "Drake_ShopApronGreen", Name = "Barista's Apron",
            Description = "A bright green apron with a steaming cup on the bib. Someone will still spell your name wrong.",
            Cost = "LinenThread:6,LeatherScraps:4,Resin:2",
        },
        new()
        {
            PrefabName = "Drake_ShopApronRed", Name = "Red Apron",
            Description = "A deep red linen apron with a gold stitched edge.",
            Cost = "LinenThread:6,LeatherScraps:4,Raspberry:4",
        },
        new()
        {
            PrefabName = "Drake_ShopApronCafe", Name = "Booth Keeper's Apron",
            Description = "A half apron for working the booth: three deep money pockets, a fistful of coins and a purse on the belt.",
            Cost = "LinenThread:4,LeatherScraps:2",
            Shape = "waist",
        },
        new()
        {
            PrefabName = "Drake_ShopApronMerchant", Name = "Merchant's Apron",
            Description = "A long tan leather apron with brass studs, a neck loop and a tied belt.",
            Cost = "LeatherScraps:8,BronzeNails:4,LinenThread:4",
            Shape = "long",
        },
    };
}
