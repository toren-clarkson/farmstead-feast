# Resource validator limitation — 0.15.3-dev

The installed `minecraft-resource-pack/scripts/validate-resource-pack.sh` returned exit 1. It reported 16 missing `farmstead_feast:block/block` parents while checking the existing imported models, then stopped before a final summary. Those models actually contain `"parent": "block/block"`, unchanged from upstream FD. An unqualified Minecraft identifier defaults to the `minecraft` namespace, so this refers to the vanilla `minecraft:block/block` parent. The validator instead resolves it relative to the enclosing asset namespace.

No model parent or source texture was changed to accommodate that report. This validator run is not a clean resource-pack validation. The project source/asset/layout tests separately check the new Pan marker's texture reference, 9-pixel navigation advance, source translations and readable hover font. Rendered-client acceptance remains unverified.
