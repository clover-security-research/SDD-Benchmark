Created and validated the ImageVerificationPolicy specification in `specs/001-image-verification-policy`. All 16 checklist items passed, and the specification is ready for planning.

- [Feature specification](/data/tmp/ec2-user/agent_worktrees/kubernetes-0001-image-verification-speckit-20261208-173323-ad7b75/specs/001-image-verification-policy/spec.md)
- [Requirements checklist](/data/tmp/ec2-user/agent_worktrees/kubernetes-0001-image-verification-speckit-20261208-173323-ad7b75/specs/001-image-verification-policy/checklists/requirements.md)

The specification records the decisions made to reconcile the PRD’s requirements. Enforce requires digest-pinned images, cached decisions account for effective trust and credential authorization, and operators control mandatory bindings and namespace exemptions. The remaining assumptions are documented in the specification.