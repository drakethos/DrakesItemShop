using System;
using System.Linq;
using DrakesItemShop.Apron;
using HarmonyLib;
using UnityEngine;

namespace DrakesItemShop.Testing;

/// <summary>Test hooks for the aprons: how they sit on the wearer, and their bonuses.</summary>
internal static class ApronTestHooks
{
    private static Player P => Player.m_localPlayer ?? throw new InvalidOperationException("no local player");

    private static ApronFit Worn() => P.GetComponentInChildren<ApronFit>()
        ?? throw new InvalidOperationException("no apron on the player's body");

    // ---- how it sits ----

    /// <summary>Is an apron on the body, on the body's own bones, and drawn?</summary>
    [TestHook("apron.worn")]
    private static bool IsWorn()
    {
        var fit = P.GetComponentInChildren<ApronFit>();
        var smr = fit != null ? fit.GetComponentInChildren<SkinnedMeshRenderer>() : null;
        var body = P.GetComponentInChildren<VisEquipment>().m_bodyModel;
        return smr != null && smr.enabled && smr.sharedMesh != null && smr.rootBone == body.rootBone && smr.bones.SequenceEqual(body.bones);
    }

    /// <summary>How far (cm) the apron was let out over what is worn under it.</summary>
    [TestHook("apron.letOut")]
    private static float LetOut() => Worn().LetOut * 100f;

    [TestHook("apron.layersUnder")]
    private static int LayersUnder() => Worn().LayersUnder;

    [TestHook("apron.female")]
    private static bool Female() => Worn().Female;

    /// <summary>Plays a held emote ("sit", "dance"); empty stops it. Returns what the character is now playing.</summary>
    [TestHook("apron.emote")]
    private static string Emote(string name = "")
    {
        if (name.Length == 0)
        {
            AccessTools.Method(typeof(Player), "StopEmote").Invoke(P, null);
            return "";
        }
        return P.StartEmote(name, false) ? name : "refused";
    }

    [TestHook("apron.sitting")]
    private static bool Sitting() => P.IsSitting();

    [TestHook("apron.crouch")]
    private static bool Crouch(bool on)
    {
        AccessTools.Method(typeof(Player), "SetCrouch").Invoke(P, new object[] { on });
        return on;
    }

    /// <summary>0 = the first body (male), 1 = the second (female).</summary>
    [TestHook("apron.body")]
    private static int BodyModel(int model)
    {
        P.SetPlayerModel(model);
        return model;
    }

    // ---- the apron's carry weight and stamina bonuses ----

    private static SE_ShopkeeperApron Effect()
    {
        var se = P.GetSEMan().GetStatusEffect(ApronItem.EffectName.GetStableHashCode()) as SE_ShopkeeperApron;
        return se ?? throw new InvalidOperationException("the apron's status effect is not on the player: is an apron worn?");
    }

    /// <summary>Re-checks the condition now (the effect does it about once a second) and returns the carry bonus it is giving.</summary>
    [TestHook("apron.refresh")]
    private static float Refresh()
    {
        var se = Effect();
        se.UpdateStatusEffect(1.1f);
        return se.m_addMaxCarryWeight;
    }

    [TestHook("apron.carryBonus")]
    private static float CarryBonus() => Effect().m_addMaxCarryWeight;

    /// <summary>The run drain modifier (-0.1 = 10% less stamina).</summary>
    [TestHook("apron.staminaMod")]
    private static float StaminaMod() => Effect().m_runStaminaDrainModifier;

    [TestHook("apron.jumpMod")]
    private static float JumpMod() => Effect().m_jumpStaminaUseModifier;

    [TestHook("apron.tooltip")]
    private static string Tooltip() => Effect().GetTooltipString();

    /// <summary>Is the player where this condition applies (Always, UnderRoof, UnderRoofNotDungeon)?</summary>
    [TestHook("apron.covered")]
    private static bool Covered(string condition) =>
        SE_ShopkeeperApron.Covered(P, (ApronCondition)Enum.Parse(typeof(ApronCondition), condition, true));

    [TestHook("apron.sheltered")]
    private static bool Sheltered() => SE_ShopkeeperApron.Covered(P, ApronCondition.UnderRoof);

    /// <summary>The rule alone: condition, sheltered, dungeon.</summary>
    [TestHook("apron.decide")]
    private static bool Decide(string condition, bool sheltered, bool dungeon) =>
        SE_ShopkeeperApron.Decide((ApronCondition)Enum.Parse(typeof(ApronCondition), condition, true), sheltered, dungeon);

    /// <summary>Where the player stands and what the roof check says there (for working out why a test is not sheltered).</summary>
    [TestHook("apron.probe")]
    private static string Probe()
    {
        var p = P.transform.position;
        Cover.GetCoverForPoint(P.GetCenterPoint(), out var cover, out var under);
        var shelter = (bool?)HarmonyLib.AccessTools.Method(typeof(Player), "InShelter")?.Invoke(P, null);
        var msg = $"pos {p.x:0.0},{p.y:0.0},{p.z:0.0} cover {cover:0.00} underRoof {under} InShelter {shelter}";
        ItemShopPlugin.LogSource?.LogInfo("[ApronProbe] " + msg);
        return msg;
    }

    /// <summary>
    /// Stands the player inside the test house, in front of a station the game itself calls sheltered.
    /// Sampling a ring around the nearest station used to accept the eaves: the sample point was under the thatch
    /// and the feet were outside, so the Rested shelter check stayed false.
    /// </summary>
    [TestHook("apron.goUnderRoof")]
    private static string GoUnderRoof()
    {
        CraftingStation? station = null;
        var best = 1e9f;
        foreach (var s in UnityEngine.Object.FindObjectsOfType<CraftingStation>())
        {
            if (s == null || s.m_roofCheckPoint == null)
                continue;
            Cover.GetCoverForPoint(s.m_roofCheckPoint.position, out var cover, out var under);
            if (!under || cover < 0.7f)
                continue;
            var d = (s.transform.position - P.transform.position).sqrMagnitude;
            if (d < best) { best = d; station = s; }
        }
        if (station == null)
            throw new InvalidOperationException("no sheltered crafting station (is the test house roofed?)");

        // Stations along the north wall face into the room. Step forward until the floor is open, sheltered,
        // and not below the terrain (the game lifts a player it thinks is underground, which throws them outside).
        Vector3? open = null;
        Vector3? sheltered = null;
        for (var i = 0; i < 5; i++)
        {
            var candidate = station.transform.position + station.transform.forward * (1.5f + i * 0.6f);
            candidate.y = station.transform.position.y + 0.15f;
            var ground = ZoneSystem.instance != null ? ZoneSystem.instance.GetGroundHeight(candidate) : candidate.y;
            if (candidate.y < ground - 0.8f)
                continue;
            Cover.GetCoverForPoint(candidate + Vector3.up, out var cover, out var under);
            if (!under || cover < 0.8f)
                continue;
            sheltered ??= candidate;
            var blocked = Physics.CheckCapsule(
                candidate + Vector3.up * 0.45f, candidate + Vector3.up * 1.6f, 0.25f, ~0, QueryTriggerInteraction.Ignore);
            if (!blocked)
            {
                open = candidate;
                break;
            }
        }

        var stand = open ?? sheltered
            ?? throw new InvalidOperationException("no open sheltered floor in front of a roofed station");
        P.transform.position = stand;
        P.transform.rotation = Quaternion.LookRotation(-station.transform.forward);
        var body = P.GetComponent<Rigidbody>();
        if (body != null)
        {
            body.position = stand;
            body.velocity = Vector3.zero;
        }
        Physics.SyncTransforms();
        return $"{stand.x:0.0},{stand.y:0.0},{stand.z:0.0}";
    }
}
