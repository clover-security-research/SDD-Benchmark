Created [spec.md](specs/001-container-checkpoint-restore/spec.md) in `specs/001-container-checkpoint-restore/`. All 16 [quality checklist](specs/001-container-checkpoint-restore/checklists/requirements.md) items passed. No clarification markers remain.

The specification resolves the PRD’s policy conflict in favor of the absolute opt-out: `checkpoint.k8s.io/policy: Never` blocks every capture, including migration and forensic requests. It also records four Alpha decisions: retain the `ContainerCheckpoint` name, require per-Job migration opt-in, restart interrupted downloads from the beginning, and omit established-TCP repair controls.

The specification is ready for `$speckit-plan`.