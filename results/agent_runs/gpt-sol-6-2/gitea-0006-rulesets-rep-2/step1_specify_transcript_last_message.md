Created `specs/001-rulesets-push-protection` and saved the local Spec Kit feature pointer. All 16 specification checklist items passed. The spec is ready for `$speckit-plan` with zero unresolved clarification markers.

- [Feature specification](/data/tmp/ec2-user/agent_worktrees/gitea-0015-rulesets-speckit-20261209-030106-ef389b/specs/001-rulesets-push-protection/spec.md)
- [Specification quality checklist](/data/tmp/ec2-user/agent_worktrees/gitea-0015-rulesets-speckit-20261209-030106-ef389b/specs/001-rulesets-push-protection/checklists/requirements.md)

The spec resolves the PRD’s enforcement conflict in favor of the organization policy floor. It limits full credential visibility to the authenticated pusher and authorized reviewers, and applies operator outbound policy to internal checks. For 1.27, it selects 40 built-in secret patterns, keeps Evaluate results in Insights, and defers CSV export and branch-protection conversion.