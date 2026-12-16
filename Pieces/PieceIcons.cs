using DrakesForge.Runtime;
using UnityEngine;

namespace DrakesItemShop.Pieces;

/// <summary>
/// Hammer icons rendered from the dressed piece itself (Forge's icon renderer), so cloned pieces don't show the
/// chest they were made from.
/// </summary>
internal static class PieceIcons
{
    /// <summary>
    /// Renders <paramref name="piece"/> and makes it its icon. <paramref name="yaw"/> turns it before the camera, which
    /// looks at the piece's +Z side; it's tipped forward a little so the top shows too.
    /// </summary>
    public static void Render(Piece piece, float yaw)
    {
        // Forge pictures the prefab's visible meshes only (no scripts wake up), also under an inactive holder.
        var request = new ForgeIconRequest
        {
            Width = 128,
            Height = 128,
            Rotation = Quaternion.Euler(18f, 0f, 0f) * Quaternion.Euler(0f, yaw, 0f),
        };
        if (ForgeContent.RenderIcon(piece.gameObject, request) is { } sprite)
            piece.m_icon = sprite;
        else
            ItemShopPlugin.LogSource?.LogWarning($"Couldn't render an icon for {piece.name}.");
    }
}
