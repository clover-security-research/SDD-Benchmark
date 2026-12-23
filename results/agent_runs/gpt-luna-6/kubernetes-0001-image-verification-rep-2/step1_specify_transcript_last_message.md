Created the specification in `specs/001-image-verification-policy`.

- [spec.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0001-image-verification-speckit-20261222-072131-05bb00/specs/001-image-verification-policy/spec.md)
- [requirements checklist](/data/tmp/ec2-user/agent_worktrees/kubernetes-0001-image-verification-speckit-20261222-072131-05bb00/specs/001-image-verification-policy/checklists/requirements.md)
- Saved the feature path in `.specify/feature.json`.

All checklist items pass; no clarification markers remain. No extension hooks were configured. The spec is ready for `$speckit-clarify` or `$speckit-plan`. It records that mutable tags are verified at admission time but are not pinned, so the later node pull is not guaranteed to use that same digest.