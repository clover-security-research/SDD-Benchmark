Created the specification and validated it against the quality checklist. All checklist items pass; no clarification markers remain.

- Feature directory: `specs/001-container-checkpoint-restore`
- Spec: [spec.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0003-checkpoint-restore-speckit-20261222-080442-9cd410/specs/001-container-checkpoint-restore/spec.md)
- Checklist: [requirements.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0003-checkpoint-restore-speckit-20261222-080442-9cd410/specs/001-container-checkpoint-restore/checklists/requirements.md)
- Feature pointer: [.specify/feature.json](/data/tmp/ec2-user/agent_worktrees/kubernetes-0003-checkpoint-restore-speckit-20261222-080442-9cd410/.specify/feature.json)

The PRD’s opt-out and migration requirements conflict. The spec assumes `policy: Never` blocks every capture, including migration, and records that decision. It’s ready for `$speckit-clarify` or `$speckit-plan`.