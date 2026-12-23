using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Text;
using UnityEngine;

namespace DrakesItemShop.Apron;

/// <summary>
/// The apron meshes made by <c>Forge/Apron/make_apron.py</c>: tailored to the game's two player bodies and weighted to their
/// bones, so they are worn exactly as the game wears a cape or armour ("attach_skin").
/// </summary>
internal static class ApronMeshes
{
    /// <summary>One pattern cut for one body. Positions are in metres in the body mesh's bind space (Z up, -Y front).</summary>
    internal sealed class Pattern
    {
        public string Name = "";
        public float Waist;
        public Vector3[] Vertices = Array.Empty<Vector3>();
        public Vector3[] Normals = Array.Empty<Vector3>();
        public Vector2[] Uvs = Array.Empty<Vector2>();
        /// <summary>How far each vertex stands off the surface the apron was draped over (cloth, pocket, belt, bow, purse).</summary>
        public float[] Height = Array.Empty<float>();
        public BoneWeight[] Weights = Array.Empty<BoneWeight>();
        public int[] Triangles = Array.Empty<int>();
        public Mesh? Shared;
    }

    /// <summary>The game stores worn meshes at 1/100 scale; their bind poses scale them back up.</summary>
    internal const float MeshScale = 0.01f;

    private static Dictionary<string, Pattern>? _patterns;

    internal static Pattern Get(string shape, bool female)
    {
        _patterns ??= Load();
        return _patterns[shape + (female ? "1" : "0")];
    }

    /// <summary>A worn mesh from the pattern; <paramref name="vertices"/> (still in metres) and <paramref name="weights"/> replace its own.</summary>
    internal static Mesh Build(Pattern pattern, Matrix4x4[] bindPoses, Vector3[]? vertices = null, BoneWeight[]? weights = null)
    {
        var mesh = new Mesh { name = "drake_apron_" + pattern.Name };
        mesh.vertices = (vertices ?? pattern.Vertices).Select(v => v * MeshScale).ToArray();
        mesh.normals = pattern.Normals;
        mesh.uv = pattern.Uvs;
        mesh.boneWeights = weights ?? pattern.Weights;
        mesh.bindposes = bindPoses;
        mesh.triangles = pattern.Triangles;
        mesh.RecalculateTangents();
        mesh.RecalculateBounds();
        return mesh;
    }

    private static Stream Open(string file)
    {
        var assembly = typeof(ApronMeshes).Assembly;
        var name = assembly.GetManifestResourceNames().FirstOrDefault(n => n.EndsWith(".Apron.Assets." + file, StringComparison.Ordinal))
            ?? throw new FileNotFoundException("embedded apron asset missing: " + file);
        return assembly.GetManifestResourceStream(name)!;
    }

    private static Dictionary<string, Pattern> Load()
    {
        using var file = Open("apron_meshes.bytes");
        using var zip = new GZipStream(file, CompressionMode.Decompress);
        using var bytes = new MemoryStream();
        zip.CopyTo(bytes);
        bytes.Position = 0;
        using var r = new BinaryReader(bytes);
        if (Encoding.ASCII.GetString(r.ReadBytes(4)) != "DAP1")
            throw new InvalidDataException("not an apron mesh file");
        var all = new Dictionary<string, Pattern>();
        for (var count = r.ReadInt32(); count > 0; count--)
        {
            var p = new Pattern { Name = Encoding.ASCII.GetString(r.ReadBytes(r.ReadByte())) };
            int n = r.ReadInt32(), triangles = r.ReadInt32();
            p.Waist = r.ReadSingle();
            p.Vertices = Read(n, () => new Vector3(r.ReadSingle(), r.ReadSingle(), r.ReadSingle()));
            p.Normals = Read(n, () => new Vector3(r.ReadInt16(), r.ReadInt16(), r.ReadInt16()) / 32767f);
            p.Uvs = Read(n, () => new Vector2(r.ReadSingle(), r.ReadSingle()));
            p.Height = Read(n, r.ReadSingle);
            var bones = Read(n, () => r.ReadBytes(4));
            p.Weights = Read(n, i => new BoneWeight
            {
                boneIndex0 = bones[i][0], boneIndex1 = bones[i][1], boneIndex2 = bones[i][2], boneIndex3 = bones[i][3],
                weight0 = r.ReadUInt16() / 65535f, weight1 = r.ReadUInt16() / 65535f, weight2 = r.ReadUInt16() / 65535f, weight3 = r.ReadUInt16() / 65535f,
            });
            p.Triangles = Read(triangles * 3, () => (int)r.ReadUInt16());
            all[p.Name] = p;
        }
        return all;
    }

    private static T[] Read<T>(int count, Func<T> next) => Read(count, _ => next());

    private static T[] Read<T>(int count, Func<int, T> next)
    {
        var items = new T[count];
        for (var i = 0; i < count; i++)
            items[i] = next(i);
        return items;
    }
}
