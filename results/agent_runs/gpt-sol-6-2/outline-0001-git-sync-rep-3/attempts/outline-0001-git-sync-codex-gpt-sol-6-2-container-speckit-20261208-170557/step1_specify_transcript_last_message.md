Created the [Git-Backed Collections specification](/data/tmp/ec2-user/agent_worktrees/outline-0001-git-sync-speckit-20261208-170557-670201/specs/001-git-backed-collections/spec.md) in `specs/001-git-backed-collections` and registered it as the active Spec Kit feature.

All 16 items in the [requirements quality checklist](/data/tmp/ec2-user/agent_worktrees/outline-0001-git-sync-speckit-20261208-170557-670201/specs/001-git-backed-collections/checklists/requirements.md) passed. The specification is ready for `$speckit-plan` and has no unresolved clarification markers.

The spec records four product decisions: From Git only makes synced pages read-only in Outline, v1 supports one folder per collection, outbound edits are grouped in a 60-second window, and initial import progress appears in the collection sync panel.

It also resolves access and offboarding conflicts in the PRD. Sync pauses when the owner loses authority, generic webhooks require authentication, private hosts must be within an approved network scope, and detailed diagnostics and webhook setup are restricted to collection managers. Git authorship and document identity claims require verification.