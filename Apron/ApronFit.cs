using System;
using System.Collections.Generic;
using UnityEngine;

namespace DrakesItemShop.Apron;

/// <summary>
/// Sits on the apron's "attach_skin", which the game itself hangs on whoever wears it (players, armour stands). It picks the cut
/// for the wearer's body and lets the apron out over the armour underneath, whichever mod the armour comes from. Bones, animation
/// and showing it to other players are the game's own armour code.
/// </summary>
public sealed class ApronFit : MonoBehaviour
{
    // The fitting map: how far out the armour reaches, by angle round the body and height up it. Above the chest the map
    // becomes a dome so straps are lifted off the shoulders rather than pushed sideways. Same sums as Forge/Apron/tailor.py.
    private const int Angles = 72, Heights = 78;
    private const float Bottom = 0.30f, Step = 0.02f;
    private const float AxisY = 0.02f, DomeAt = 1.42f, DomeScale = 0.25f;
    /// <summary>Ease over the armour (metres): more below the belt, where legs push it about.</summary>
    private const float ClearanceAbove = 0.012f, ClearanceBelow = 0.03f;
    /// <summary>How much of the armour's own bone weights the skirt takes on, so it swings with the plates and pouches under it.</summary>
    private const float Follow = 0.75f;
    private const float Poll = 0.25f;

    /// <summary>The pattern to cut ("full", "long" or "waist"); set on the item prefab.</summary>
    public string m_shape = "full";

    private VisEquipment? _wearer;
    private SkinnedMeshRenderer? _renderer;
    private Mesh? _own;
    private int _fittedTo;
    private float _next;

    /// <summary>For tests: how far the most let-out vertex moved (metres), and how many armour meshes are underneath.</summary>
    internal float LetOut { get; private set; }
    internal int LayersUnder { get; private set; }
    internal bool Female { get; private set; }

    private void Start()
    {
        _wearer = GetComponentInParent<VisEquipment>();
        _renderer = GetComponentInChildren<SkinnedMeshRenderer>(true);
        if (_wearer == null || _wearer.m_bodyModel == null || _renderer == null)
        {
            enabled = false;
            return;
        }
        Refit();
    }

    private void LateUpdate()
    {
        if (Time.time < _next)
            return;
        _next = Time.time + Poll;
        Refit();
    }

    private void Refit()
    {
        var body = _wearer!.m_bodyModel;
        if (body == null || body.sharedMesh == null)
            return;
        var under = Underneath(body);
        var key = body.sharedMesh.GetInstanceID();
        foreach (var layer in under)
            key = key * 31 + layer.sharedMesh.GetInstanceID();
        if (key == _fittedTo)
            return;
        _fittedTo = key;                                // set first: a mesh that can't be fitted isn't retried every poll
        try
        {
            Fit(body, under);
        }
        catch (Exception ex)
        {
            ItemShopPlugin.LogSource?.LogWarning($"[Apron] couldn't fit the apron, wearing it as cut: {ex}");
        }
    }

    /// <summary>Everything else skinned to the wearer's body: chest and leg armour, belts.</summary>
    private List<SkinnedMeshRenderer> Underneath(SkinnedMeshRenderer body)
    {
        var bones = body.sharedMesh.bindposes.Length;
        var found = new List<SkinnedMeshRenderer>();
        foreach (var smr in body.transform.parent.GetComponentsInChildren<SkinnedMeshRenderer>(false))
        {
            if (smr == body || smr == _renderer || smr.sharedMesh == null || smr.GetComponentInParent<ApronFit>() != null)
                continue;
            if (smr.rootBone == body.rootBone && smr.sharedMesh.isReadable && smr.sharedMesh.bindposes.Length == bones)
                found.Add(smr);
        }
        return found;
    }

    private void Fit(SkinnedMeshRenderer body, List<SkinnedMeshRenderer> under)
    {
        var models = _wearer!.m_models;
        Female = models != null && models.Length > 1 && models[1].m_mesh == body.sharedMesh;
        var pattern = ApronMeshes.Get(m_shape, Female);
        LayersUnder = under.Count;
        LetOut = 0f;

        Vector3[]? vertices = null;
        BoneWeight[]? weights = null;
        if (under.Count > 0)
        {
            var arms = ArmBones(body);
            var map = new float[Heights, Angles];
            var surface = new List<(Vector3 Point, BoneWeight Weight)>();
            foreach (var layer in under)
                Measure(layer.sharedMesh, arms, pattern.Waist, map, surface);
            vertices = Let(pattern, Spread(map, pattern.Waist));
            weights = Swing(pattern, vertices, surface, body.sharedMesh.bindposes.Length);
        }

        var mesh = ApronMeshes.Build(pattern, body.sharedMesh.bindposes, vertices, weights);
        _renderer!.sharedMesh = mesh;
        _renderer.localBounds = body.localBounds;       // the body's own culling box leaves room for every animation
        if (_own != null)
            Destroy(_own);
        _own = mesh;
    }

    private void OnDestroy()
    {
        if (_own != null)
            Destroy(_own);
    }

    /// <summary>Sleeves and gauntlets don't hold an apron out.</summary>
    private static bool[] ArmBones(SkinnedMeshRenderer body)
    {
        var bones = body.bones;
        var arms = new bool[bones.Length];
        for (var i = 0; i < bones.Length; i++)
            for (var t = bones[i]; t != null && t != body.rootBone; t = t.parent)
                if (t.name is "LeftArm" or "RightArm")
                    arms[i] = true;
        return arms;
    }

    /// <summary>A point as angle, height up the map, distance out, and the direction "out" there.</summary>
    private static void Locate(Vector3 p, out float angle, out float height, out float radius, out Vector3 outward)
    {
        float x = p.x, y = p.y - AxisY, up = p.z - DomeAt;
        angle = Mathf.Atan2(x, -y) * Mathf.Rad2Deg;
        var flat = Mathf.Sqrt(x * x + y * y);
        if (up > 0f)
        {
            radius = Mathf.Sqrt(flat * flat + up * up);
            height = DomeAt + Mathf.Atan2(up, flat) * DomeScale;
            outward = new Vector3(x, y, up) / Mathf.Max(radius, 1e-6f);
        }
        else
        {
            radius = flat;
            height = p.z;
            outward = new Vector3(x, y, 0f) / Mathf.Max(radius, 1e-6f);
        }
    }

    private static void Measure(Mesh mesh, bool[] arms, float waist, float[,] map, List<(Vector3, BoneWeight)> surface)
    {
        var vertices = mesh.vertices;
        var weights = mesh.boneWeights;
        if (weights.Length != vertices.Length)
            return;
        var skip = new bool[vertices.Length];
        bool Arm(int bone) => bone < arms.Length && arms[bone];
        for (var i = 0; i < vertices.Length; i++)
        {
            var w = weights[i];
            skip[i] = (Arm(w.boneIndex0) ? w.weight0 : 0f) + (Arm(w.boneIndex1) ? w.weight1 : 0f)
                      + (Arm(w.boneIndex2) ? w.weight2 : 0f) + (Arm(w.boneIndex3) ? w.weight3 : 0f) >= 0.35f;
            vertices[i] /= ApronMeshes.MeshScale;
            if (!skip[i] && vertices[i].y < 0.12f)
                surface.Add((vertices[i], w));
        }

        var triangles = mesh.triangles;
        for (var t = 0; t < triangles.Length; t += 3)
        {
            int ia = triangles[t], ib = triangles[t + 1], ic = triangles[t + 2];
            if (skip[ia] || skip[ib] || skip[ic])
                continue;
            Vector3 a = vertices[ia], ab = vertices[ib] - a, ac = vertices[ic] - a;
            var longest = Mathf.Max(ab.magnitude, Mathf.Max(ac.magnitude, (ab - ac).magnitude));
            var n = Mathf.Min(60, (int)(longest / 0.012f) + 1);
            for (var i = 0; i <= n; i++)
            {
                for (var j = 0; i + j <= n; j++)
                {
                    Locate(a + ab * (i / (float)n) + ac * (j / (float)n), out var angle, out var height, out var radius, out _);
                    var h = Mathf.FloorToInt((height - Bottom) / Step);
                    if (h < 0 || h >= Heights)
                        continue;
                    var k = Mathf.FloorToInt((angle + 180f) / 5f) % Angles;
                    var reach = radius + (height < waist ? ClearanceBelow : ClearanceAbove);
                    if (reach > map[h, k])
                        map[h, k] = reach;
                }
            }
        }
    }

    /// <summary>Cloth eases over an edge instead of stepping, and hangs down from whatever holds it out.</summary>
    private static float[,] Spread(float[,] map, float waist)
    {
        for (var pass = 0; pass < 8; pass++)
        {
            var next = (float[,])map.Clone();
            for (var h = 0; h < Heights; h++)
            {
                for (var k = 0; k < Angles; k++)
                {
                    var best = next[h, k];
                    best = Mathf.Max(best, Mathf.Max(map[h, (k + 1) % Angles], map[h, (k + Angles - 1) % Angles]) - 0.008f);
                    if (h > 0)
                        best = Mathf.Max(best, map[h - 1, k] - 0.010f);
                    if (h < Heights - 1)
                        best = Mathf.Max(best, map[h + 1, k] - 0.010f);
                    next[h, k] = best;
                }
            }
            map = next;
        }
        for (var h = (int)((waist - Bottom) / Step); h >= 0; h--)
            for (var k = 0; k < Angles; k++)
                map[h, k] = Mathf.Max(map[h, k], map[h + 1, k] - 0.001f);
        return map;
    }

    /// <summary>
    /// The skirt's bone weights, mostly taken over from the armour right behind it. Cut for bare legs, it would lag behind a thigh
    /// plate or a belt pouch that turns with one leg, and they would come through at every step.
    /// </summary>
    private static BoneWeight[] Swing(ApronMeshes.Pattern pattern, Vector3[] vertices, List<(Vector3 Point, BoneWeight Weight)> surface, int bones)
    {
        var result = (BoneWeight[])pattern.Weights.Clone();
        var sum = new float[bones];
        for (var i = 0; i < result.Length; i++)
        {
            var p = vertices[i];
            var share = Follow * Mathf.Clamp01((pattern.Waist + 0.02f - p.z) / 0.25f);
            if (share <= 0f || p.y > 0.10f)             // the bow and its tails keep to the hips
                continue;
            Array.Clear(sum, 0, bones);
            var total = 0f;
            foreach (var (point, weight) in surface)
            {
                var d = (point - p).sqrMagnitude;
                if (d > 0.0625f)
                    continue;
                var near = 1f / ((d + 0.0009f) * (d + 0.0009f));
                total += near;
                Add(sum, weight, near);
            }
            if (total <= 0f)
                continue;
            for (var b = 0; b < bones; b++)
                sum[b] *= share / total;
            Add(sum, result[i], 1f - share);
            result[i] = Strongest(sum);
        }
        return result;
    }

    private static void Add(float[] sum, BoneWeight w, float scale)
    {
        sum[w.boneIndex0] += w.weight0 * scale;
        sum[w.boneIndex1] += w.weight1 * scale;
        sum[w.boneIndex2] += w.weight2 * scale;
        sum[w.boneIndex3] += w.weight3 * scale;
    }

    /// <summary>The four biggest shares, made to add up to one. Empties <paramref name="sum"/>'s biggest entries as it goes.</summary>
    private static BoneWeight Strongest(float[] sum)
    {
        var bone = new int[4];
        var weight = new float[4];
        var total = 0f;
        for (var n = 0; n < 4; n++)
        {
            for (var b = 1; b < sum.Length; b++)
                if (sum[b] > sum[bone[n]])
                    bone[n] = b;
            total += weight[n] = sum[bone[n]];
            sum[bone[n]] = 0f;
        }
        return new BoneWeight
        {
            boneIndex0 = bone[0], boneIndex1 = bone[1], boneIndex2 = bone[2], boneIndex3 = bone[3],
            weight0 = weight[0] / total, weight1 = weight[1] / total, weight2 = weight[2] / total, weight3 = weight[3] / total,
        };
    }

    private Vector3[] Let(ApronMeshes.Pattern pattern, float[,] map)
    {
        var result = new Vector3[pattern.Vertices.Length];
        for (var i = 0; i < result.Length; i++)
        {
            var p = pattern.Vertices[i];
            Locate(p, out var angle, out var height, out var radius, out var outward);
            var fk = (angle + 180f) / 5f - 0.5f;
            var fh = Mathf.Clamp((height - Bottom) / Step - 0.5f, 0f, Heights - 1.001f);
            var k0 = Mathf.FloorToInt(fk);
            var h0 = (int)fh;
            float a = fh - h0, b = fk - k0;
            k0 = (k0 + Angles) % Angles;
            var k1 = (k0 + 1) % Angles;
            var wanted = Mathf.Lerp(Mathf.Lerp(map[h0, k0], map[h0, k1], b), Mathf.Lerp(map[h0 + 1, k0], map[h0 + 1, k1], b), a);
            var push = Mathf.Max(0f, wanted - (radius - pattern.Height[i]));
            LetOut = Mathf.Max(LetOut, push);
            result[i] = p + outward * push;
        }
        return result;
    }
}
