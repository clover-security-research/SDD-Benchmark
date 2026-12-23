**Specification complete.**

- `SPECIFY_FEATURE_DIRECTORY`: `specs/001-channel-feeds`
- `SPEC_FILE`: [spec.md](/data/tmp/ec2-user/agent_worktrees/zulip-0004-channel-feeds-speckit-20261222-204708-861e8a/specs/001-channel-feeds/spec.md)
- Checklist: [requirements.md](/data/tmp/ec2-user/agent_worktrees/zulip-0004-channel-feeds-speckit-20261222-204708-861e8a/specs/001-channel-feeds/checklists/requirements.md) — all items pass; no clarification markers remain.
- `.specify/feature.json` points to the new feature directory. No after-specify hooks are configured.

The PRD’s open questions are recorded as assumptions. I also resolved the credential export conflict in favor of keeping secrets out of exports; imported authenticated feeds require credentials to be entered again.

Ready for `$speckit-plan`.