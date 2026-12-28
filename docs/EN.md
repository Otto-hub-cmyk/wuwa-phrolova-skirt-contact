# Suxian H7 · Wuthering Waves / Phrolova

**Intermittent clipping remains.** The same movement can be covered in one run and poke through in another. Matching high-waist hosiery makes most remaining artifacts hard to see. This is visual masking in addition to a geometric correction. Terrain and lighting are plausible factors, with no isolated causal test yet.

[Download](https://github.com/Otto-hub-cmyk/wuwa-phrolova-skirt-contact/releases/latest) · [Interactive gallery](https://otto-hub-cmyk.github.io/skirt-contact.html) · [Evidence](results.json) · [License scope](../NOTICE.md)

## Build a local copy

Use DX12 with ray tracing off for the contact test. The [Overtone guide](https://tonewright.dev/shaders.html#what-you-cant-do-yet) says the geometry-shader layer is skipped with ray tracing on. Visible fabric alone cannot confirm that the corrective displacement ran.

Obtain [the original white dress v2 by 327532 / bili素素labr](https://www.caimogu.cc/post/2139256.html) separately. Import it into [Timbre](https://tonewright.dev/) and open its model. Keep the untouched import including `mer.glb`, `per.glb`, textures, `.overtone/base` and `.overtone/original`. The source archive by itself is insufficient.

On Windows with 64-bit Python 3.13, unzip the kit outside your wardrobe. `Install.cmd` creates a private virtual environment and installs NumPy and Pillow. Select the unedited import and a separate output parent. The CLI equivalent after installing `requirements.txt` is below.

```sh
python build.py "path/to/white-v2" --check-only
python build.py "path/to/white-v2" --output "path/to/new/Suxian"
python tools/check_install.py "path/to/new/Suxian"
```

Close the game. Drop the new folder into Timbre and equip it on its own. Choose stage 9 with clearance on and the debug card off. Stage 8 uses the lower-leg field only. Stage 0 removes the extra displacement while retaining silk, hosiery and rigging. To revert, equip your preserved original. Third-party mods can put an account at risk.

This is a version-specific patch. The reference is an existing import with description format 79 and base export 30. The generated outfit uses format 98 and was checked in Overtone 26.1224.0. Converters can produce different layouts from the same archive. Never bypass a failed input or integrity check.

## Scope and results

The 16 × 6 rig provides the underlying drape. Off-screen helper geometry captures skinned reference points. A geometry shader applies a bounded field to two garment layers, leaving pixel shading to the game. The live function uses current spatial relationships, with seven segments per leg. It carries no per-vertex velocity across draws.

In two 60 Hz reconstructions, moving from stage 8 to the earlier stage 9 reduced cumulative unique intersected leg triangles by 29.32% and 2.15%, respectively. These are tuning and review sequences. They do not measure visible pixels. In a later 601-step sequence the final release reduced thigh counts by 60 but increased knee and lower-leg counts by 12. The number of samples with intersections stayed at 84. Tapping dash and immediately stopping can expose a small patch even when a longer run appears clean.

For unusual poses we would test a persistent cloth proxy, continuous swept contacts, seams, bend and stretch constraints, and consistent position and normal transfer. The independent NeDO experiment did not reach a real-time budget here. A promising next step for Overtone would be an instance-local dependency from a picture of pieces to a once-per-model compute pass, then a geometry stage. WWMI has GPU skeleton merging and position writes on its DX11 path. Cross-frame state and ordering still need validation. Neither a full physics solver nor a WWMI port is included.

## Asset-free examples

For further work see the [DX12 port comparison](WWMI-DX12.md) and [Overtone feature request](https://github.com/tonewright/overtone-releases/issues/673). There are independent WWMI DX12 ports. We have not run this dress on them.

Run `python examples/stride.py` and `python -m unittest discover -s tests -v` from the project root. For the constrained fitting example and the analytic capsule check, add SciPy and run `python examples/fit.py` and `python examples/validate_intervals.py`. The synthetic examples teach the method. They do not recreate private captures.
