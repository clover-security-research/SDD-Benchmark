**Specification complete.**

- `SPECIFY_FEATURE_DIRECTORY`: `specs/001-container-checkpoint-api`
- `SPEC_FILE`: [spec.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0003-checkpoint-restore-speckit-20261222-082305-5d377f/specs/001-container-checkpoint-api/spec.md)
- Checklist: [requirements.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0003-checkpoint-restore-speckit-20261222-082305-5d377f/specs/001-container-checkpoint-api/checklists/requirements.md) — all items pass; no unresolved clarification markers.
- Feature pointer: [.specify/feature.json](/data/tmp/ec2-user/agent_worktrees/kubernetes-0003-checkpoint-restore-speckit-20261222-082305-5d377f/.specify/feature.json)

The conflicting migration exception for `Never` was resolved in favor of the hard opt-out, and the PRD’s other open questions are recorded as assumptions. No extension hooks were registered. The spec is ready for `$speckit-clarify` or `$speckit-plan`.