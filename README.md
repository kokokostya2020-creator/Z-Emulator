# Z — PlayStation 1 / 2 emulator for iPhone

Development version 0.1.0. Z is an independent modification of [Provenance](https://github.com/Provenance-Emu/Provenance), not an official Sony or Provenance app.

## Source and build

This repository carries the complete Z source patch against the pinned upstream revision `698f7f906016e2613a43e0aa9d906c17a8fca2bc`. It includes the mixed PS1/PS2 library, controller skins, game import, genre tower scene, core integration, and build verification.

- To reconstruct the full source locally, run `python3 prepare_z_checkout.py --destination Z-source` (Git and Python required). The helper verifies the patch and does not push anything.
- In GitHub **Actions**, select **Build Z iPhone IPA** and click **Run workflow**. On success download the `Z-iPhone` artifact, then unzip it to find `Z-iPhone.ipa`.
- IPA is unsigned; sign with an appropriate personal signing/sideloading method before installation. PS2 compatibility, JIT and performance require device testing.
- No commercial ROM, BIOS, personal recording, or game screenshots are included. Supply your own lawfully obtained game/BIOS files.

Upstream license and attribution are preserved in the reconstructed source and included in LICENSE.md and LICENSES.md. The Z patch is distributed with the upstream license terms applicable to the modified code. See the upstream repository for full notices.
