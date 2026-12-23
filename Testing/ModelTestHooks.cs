using System;
using System.Linq;
using DrakesItemShop.Mail;
using DrakesItemShop.Storefront;
using HarmonyLib;
using UnityEngine;

namespace DrakesItemShop.Testing;

/// <summary>Test hooks for looking at models: a camera that circles the player or a piece, and ways to set moving parts going.</summary>
internal static class ModelTestHooks
{
    private static Transform? _target;
    private static float _yaw, _pitch, _dist, _focus;

    /// <summary>Holds the camera at a view of a piece (or the player) so the next <c>screenshot</c> step shows it; yaw 0 looks at its +Z side.</summary>
    [TestHook("model.view")]
    private static bool View(GameObject? target = null, float yaw = 0f, float focus = 1.0f, float dist = 2.3f, float pitch = 8f)
    {
        _target = target != null ? target.transform : Player.m_localPlayer.transform;
        (_yaw, _focus, _dist, _pitch) = (_target.eulerAngles.y + yaw, focus, dist, pitch);
        return true;
    }

    [TestHook("model.viewOff")]
    private static bool ViewOff()
    {
        _target = null;
        return true;
    }

    /// <summary>Where a moving part is now: its offset from the piece in cm plus its turn in degrees (0 = as modelled).</summary>
    [TestHook("model.moved")]
    private static float Moved(string part, GameObject? target = null)
    {
        var t = target!.GetComponentsInChildren<MeshRenderer>(true).FirstOrDefault(r => StorefrontModel.MeshName(r.name) == part)?.transform
            ?? throw new InvalidOperationException($"no part '{part}'");
        return t.localPosition.magnitude * 100f + Quaternion.Angle(t.localRotation, Quaternion.identity);
    }

    [TestHook("model.ringTill")]
    private static bool RingTill(GameObject? target = null)
    {
        target!.GetComponent<TradeCounterBehaviour>().RingTill();
        return true;
    }

    [TestHook("model.mailFlap")]
    private static bool MailFlap(bool open, GameObject? target = null)
    {
        target!.GetComponent<MailboxBehaviour>().SetFlap(open);
        return true;
    }

    [HarmonyPatch(typeof(GameCamera), "LateUpdate")]
    private static class CameraPatch
    {
        [HarmonyPostfix]
        private static void Postfix(GameCamera __instance)
        {
            if (_target == null)
                return;
            var at = _target.position + Vector3.up * _focus;
            __instance.transform.position = at + Quaternion.Euler(-_pitch, _yaw, 0f) * Vector3.forward * _dist;
            __instance.transform.rotation = Quaternion.LookRotation(at - __instance.transform.position, Vector3.up);
        }
    }
}
