# Forge/Mailbox

- `make_mailbox_post.py`: the Norse mailbox on its post (`mailbox_post.glb`). Uses the shared `Forge/kit.py`.
- `make_mailbox.py`: the tabletop drop box (`mailbox_tabletop.glb`). Its `post` mode made the first mailbox and is no longer used, so
  the `mailbox_post*.blend` files here show that older model.
- `make_pobox.py`, `make_postwall.py`: the post wall.

`Mailbox/MailboxPiece.cs` turns the `Flap`, `Door` and `Flag` parts about fixed hinge points, so those must not move. Copy a changed
.glb to `Mailbox/Generated/Assets/models` too. The post's `Dark` and `Stone` materials are set in `MailboxPiece.DressPostBox`.
