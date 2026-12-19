# Glossary

Terms used in specs, tests and agent prompts. Items marked *unconfirmed* are assumptions
from the blueprint and need checking against HARMAN's documentation.

| Term | Meaning |
| --- | --- |
| CQuence Loop | HARMAN's browser-based toolchain: cloud IDE, virtual targets, test management and device-farm connections. It is the product under test. |
| Target | One device under test. `virtual` runs in the cloud, `real` is a device in the farm, `fake` is this framework's in-memory simulation. |
| Device farm | A pool of real devices that tests reserve, flash and release. |
| Image | A CQuence software build that runs on a target. |
| Image version | Dotted numbers such as `2026.11.2`. *Unconfirmed.* |
| Channel | A stream of images such as `nightly` or `release`. *Unconfirmed.* |
| Session | One running use of a target by a user. *Unconfirmed API.* |
| Capability | Something an image supports, such as `bluetooth`. Specs list theirs under `requires`. |
| Capability manifest | All capabilities of an image on a target. It decides which tests apply. |
| Story ID, spec ID | `CQL-123` and `CQL-123-TC01`. |
| Parity defect | The same test gives different results on virtual and real targets. |
