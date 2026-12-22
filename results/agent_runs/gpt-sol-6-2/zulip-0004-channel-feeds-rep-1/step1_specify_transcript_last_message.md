Created the Channel Feeds specification in `specs/001-channel-feeds` and registered it as the active Spec Kit feature.

- [Feature specification](/data/tmp/ec2-user/agent_worktrees/zulip-0009-channel-feeds-speckit-20261208-231520-a31fe3/specs/001-channel-feeds/spec.md)
- [Quality checklist](/data/tmp/ec2-user/agent_worktrees/zulip-0009-channel-feeds-speckit-20261208-231520-a31fe3/specs/001-channel-feeds/checklists/requirements.md) — all 16 checks passed, with no unresolved clarification markers.

The specification records the decisions made from the PRD. Signed links return an empty feed when the reader loses access. OPML exports omit credentials, and imported feeds that need replacements stay paused. Company-network feeds use operator-authorized destinations. Category templates, hourly digests, JSON Feed reactions, and native mobile menu actions are deferred.

Ready for `$speckit-plan`.