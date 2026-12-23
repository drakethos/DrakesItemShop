# Forge/Apron

The shop aprons as real clothing: a mesh tailored to the game's two player bodies and weighted to their bones, worn through the
game's own `attach_skin` the way capes and armour are.

- `make_apron.py` cuts the patterns (`full`, `long`, `waist`), paints the textures and icons, and writes everything into
  `Apron/Assets`. The list of styles at the top uses the same prefab names as `Apron/ApronStyles.cs`.
- `tailor.py` is the library: draping, straps, bone weights, posing, and the fitting over armour.

Run (Blender 4.0 or later):

    blender -b --python make_apron.py -- <game json folder> <assets out> <preview folder> [quick]

`<game json folder>` holds the player bodies and a few armour meshes read out of the installed game (positions, triangles, bone
weights, bind poses). They are the game's own meshes, so they are not in this repo. `quick` skips the pictures and icons.

It prints how many points of skin come through the cloth when standing, running, crouching and swinging, and how much of the neck
strap is under the skin. One or two points of a centimetre in a crouch is as good as the game's own clothes; more is a mistake.

In game `Apron/ApronFit.cs` picks the cut for the wearer's body and lets the apron out over whatever armour is under it. It does the
same sums as `armour_map`, `spread` and `fit_over` in `tailor.py`: change both together.
