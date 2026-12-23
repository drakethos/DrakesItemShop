using System;
using System.Collections.Generic;
using System.Linq;
using DrakesItemShop.Pieces;
using HarmonyLib;
using DrakeModsLibs.Forge;
using DrakesForge.Runtime;
using UnityEngine;

namespace DrakesItemShop.Apron;

/// <summary>
/// The shopkeeper aprons: cape-slot cosmetics (so they layer over any armor) that carry a little extra, "Open for business".
/// Each item is a clone of the linen cape whose worn mesh ("attach_skin") is swapped for an apron tailored to the player's body
/// (<see cref="ApronMeshes"/>), so the game wears, animates and shows it like any other clothing; <see cref="ApronFit"/> lets it
/// out over the armour underneath.
/// </summary>
internal static class ApronItem
{
    internal const string EffectName = "SE_Drake_Shopkeeper";
    private const string CloneSource = "CapeLinen";

    /// <summary>A lit piece material borrowed for the apron (its texture and colour are replaced).</summary>
    private static Material? ClothMaterial;

    private static StatusEffect? _effect;

    internal static void Register()
    {
        try
        {
            // An ordinary lit piece material (plain texture and colour). The cape's own creature-shader material has hue / style
            // controls that turned cream cloth black and brown leather red.
            var chest = ForgeContent.GetPrefab("piece_chest_wood");
            ClothMaterial = chest == null ? null
                : chest.GetComponentsInChildren<Renderer>(true).SelectMany(r => r.sharedMaterials)
                    .FirstOrDefault(m => m != null && m.shader != null && m.shader.name == "Custom/Piece");
            foreach (var style in ApronStyles.All)
                RegisterOne(style);
        }
        catch (Exception ex)
        {
            ItemShopPlugin.LogSource?.LogError($"[Apron] couldn't register the aprons: {ex}");
        }
    }

    private static void RegisterOne(ApronStyle style)
    {
        var token = "$" + style.PrefabName.ToLowerInvariant();
        var config = new ForgeItemConfig
        {
            Name = token + "_name",
            Description = token + "_desc",
            CraftingStation = CraftingStations.Workbench,
            Icon = ForgeTextures.Sprite(typeof(ApronItem).Assembly, style.PrefabName + "_icon.png"),
            Requirements = DisplayCasePiece.ParseCost(style.Cost, style.PrefabName)
                .Select(c => new ForgeRequirement(c.Item, c.Amount, 0, true)).ToArray(),
        };
        var apron = new ForgeItem(style.PrefabName, CloneSource, config);
        if (apron.ItemDrop == null)
        {
            ItemShopPlugin.LogSource?.LogError($"[Apron] clone '{CloneSource}' has no ItemDrop.");
            return;
        }

        Dress(apron.ItemPrefab, style);

        var shared = apron.ItemDrop.m_itemData.m_shared;
        shared.m_armor = 0f;
        shared.m_armorPerLevel = 0f;
        shared.m_movementModifier = 0f;
        shared.m_maxQuality = 1;
        shared.m_useDurability = false;
        shared.m_weight = 0.5f;
        shared.m_equipStatusEffect = Effect();

        ForgeContent.AddItem(apron);
        apron.ItemDrop.m_itemData.m_dropPrefab = apron.ItemPrefab;
        ItemShopPlugin.LogSource?.LogInfo($"[Apron] Registered {style.PrefabName}");
    }

    /// <summary>Swaps the cape hanging from "attach_skin" for the apron. The dropped model (a folded cloth) stays.</summary>
    private static void Dress(GameObject prefab, ApronStyle style)
    {
        var worn = prefab.transform.Find("attach_skin");
        var cape = worn != null ? worn.GetComponentInChildren<SkinnedMeshRenderer>(true) : null;
        if (worn == null || cape == null || cape.sharedMesh == null)
        {
            ItemShopPlugin.LogSource?.LogError($"[Apron] {style.PrefabName}: '{CloneSource}' has no worn mesh to replace.");
            return;
        }

        // Capes, armour and both bodies share one skeleton and one set of bind poses.
        var pattern = ApronMeshes.Get(style.Shape, false);
        pattern.Shared ??= ApronMeshes.Build(pattern, cape.sharedMesh.bindposes);
        var go = new GameObject("drake_apron") { layer = cape.gameObject.layer };
        go.transform.SetParent(worn, false);
        var renderer = go.AddComponent<SkinnedMeshRenderer>();
        renderer.sharedMesh = pattern.Shared;
        renderer.sharedMaterial = Cloth(style);
        renderer.localBounds = cape.localBounds;
        UnityEngine.Object.DestroyImmediate(cape.gameObject);
        (worn.GetComponent<ApronFit>() ?? worn.gameObject.AddComponent<ApronFit>()).m_shape = style.Shape;
    }

    private static Material Cloth(ApronStyle style)
    {
        var material = ClothMaterial != null ? new Material(ClothMaterial) : new Material(Shader.Find("Standard"));
        material.name = style.PrefabName;
        material.color = new Color(1f, 0.94f, 0.86f);   // a little warm: the game's blue shade turns plain cream teal
        if (ForgeTextures.Load(typeof(ApronItem).Assembly, style.PrefabName + ".png") is { } texture)
        {
            texture.wrapMode = TextureWrapMode.Repeat;  // the belt and straps run their leather round more than once
            material.mainTexture = texture;
        }
        // No inherited normal map, gloss map or glow from the borrowed material.
        foreach (var property in new[] { "_BumpMap", "_MetallicGlossMap", "_EmissionMap", "_NormalTex", "_MetalGlossTex" })
            if (material.HasProperty(property))
                material.SetTexture(property, null);
        if (material.HasProperty("_EmissionColor"))
            material.SetColor("_EmissionColor", Color.black);
        if (material.HasProperty("_Glossiness"))
            material.SetFloat("_Glossiness", 0.05f);
        if (material.HasProperty("_Metallic"))
            material.SetFloat("_Metallic", 0f);
        return material;
    }

    private static StatusEffect Effect()
    {
        if (_effect != null)
            return _effect;
        var effect = ScriptableObject.CreateInstance<SE_ShopkeeperApron>();
        effect.name = EffectName;
        effect.m_name = "$drake_shopapron_effect";
        effect.m_tooltip = "$drake_shopapron_effect_tip";
        ForgeContent.AddStatusEffect(effect);
        return _effect = effect;
    }
}

#if DEBUG
/// <summary>For trying them on: one of each apron in your inventory on entering the world (config 09 Apron).</summary>
[HarmonyPatch(typeof(Player), "OnSpawned")]
internal static class ApronGivePatch
{
    private static bool _given;

    [HarmonyPostfix]
    private static void Postfix(Player __instance)
    {
        if (_given || __instance != Player.m_localPlayer || !ApronSettings.GiveApron)
            return;
        _given = true;
        __instance.StartCoroutine(Give(__instance));
    }

    private static System.Collections.IEnumerator Give(Player player)
    {
        yield return new WaitForSeconds(3f);
        if (player == null || ObjectDB.instance == null)
            yield break;
        var inventory = player.GetInventory();
        foreach (var style in ApronStyles.All)
        {
            var prefab = ObjectDB.instance.GetItemPrefab(style.PrefabName);
            if (prefab == null)
                continue;
            var have = false;
            foreach (var item in inventory.GetAllItems())
                if (item.m_dropPrefab != null && item.m_dropPrefab.name == style.PrefabName)
                    have = true;
            if (!have)
                inventory.AddItem(prefab, 1);
        }
        ItemShopPlugin.LogSource?.LogInfo("[Apron] gave you one of each apron you didn't have (turn off 09 Apron > Give apron to stop this).");
    }
}

#endif

internal static class ApronSettings
{
    private static BepInEx.Configuration.ConfigEntry<float>? _carry;
    private static BepInEx.Configuration.ConfigEntry<int>? _stamina;
    private static BepInEx.Configuration.ConfigEntry<ApronCondition>? _condition;

    /// <summary>Extra carry weight while the apron's condition holds.</summary>
    internal static float CarryBonus => _carry?.Value ?? 50f;

    /// <summary>Percent less stamina used (running, jumping, swimming, sneaking, dodging, attacking, blocking).</summary>
    internal static int StaminaCut => _stamina?.Value ?? 10;

    internal static ApronCondition Condition => _condition?.Value ?? ApronCondition.UnderRoofNotDungeon;

#if DEBUG
    private static BepInEx.Configuration.ConfigEntry<bool>? _give;

    internal static bool GiveApron => _give?.Value ?? false;

#endif

    /// <summary>Synced entries <see cref="Bind"/> registers (for the mod's expected-count check).</summary>
    internal const int SyncedEntryCount = 3;

    internal static void Bind(BepInEx.Configuration.ConfigFile config)
    {
        const string section = "09 Apron";
        _carry = Config.ItemShopConfig.Synced(config, section, "Carry weight bonus", 50f,
            "Extra carry weight the shopkeeper aprons give while their condition holds. 0 = none.",
            new BepInEx.Configuration.AcceptableValueRange<float>(0f, 500f));
        _stamina = Config.ItemShopConfig.Synced(config, section, "Stamina use reduction", 10,
            "Percent less stamina used for running, jumping, swimming, sneaking, dodging, attacking and blocking while the apron's condition holds. 0 = none.",
            new BepInEx.Configuration.AcceptableValueRange<int>(0, 90));
        _condition = Config.ItemShopConfig.Synced(config, section, "Bonus applies", ApronCondition.UnderRoofNotDungeon,
            "Always, UnderRoof (any roof, dungeons too) or UnderRoofNotDungeon (houses, sheds and shops, but not dungeons).");
#if DEBUG
        _give = config.Bind(section, "Give apron", false,
            "Debug builds only: put one of each apron in your inventory when you enter the world (once per game start).");
#endif
    }
}
