Created the implementation plan for `001-email-in-channel-posting` and its Phase 0/1 design artifacts:

- [plan.md](/data/tmp/ec2-user/agent_worktrees/zulip-0002-email-in-channel-posting-speckit-20261222-203118-cc4cc2/specs/001-email-in-channel-posting/plan.md)
- [research.md](/data/tmp/ec2-user/agent_worktrees/zulip-0002-email-in-channel-posting-speckit-20261222-203118-cc4cc2/specs/001-email-in-channel-posting/research.md)
- [data-model.md](/data/tmp/ec2-user/agent_worktrees/zulip-0002-email-in-channel-posting-speckit-20261222-203118-cc4cc2/specs/001-email-in-channel-posting/data-model.md)
- [email-in-contract.md](/data/tmp/ec2-user/agent_worktrees/zulip-0002-email-in-channel-posting-speckit-20261222-203118-cc4cc2/specs/001-email-in-channel-posting/contracts/email-in-contract.md)
- [quickstart.md](/data/tmp/ec2-user/agent_worktrees/zulip-0002-email-in-channel-posting-speckit-20261222-203118-cc4cc2/specs/001-email-in-channel-posting/quickstart.md)

The plan reuses Zulip’s existing gateway and message pipeline. It records two design assumptions: trusted DMARC-aligned ingress plus exact verified-address matching is the authentication boundary (DMARC authenticates a domain, not an individual mailbox), and subjectless posts use Zulip’s empty topic because channels have no default-topic setting. No extension hooks were configured. I did not implement code or run tests; `tasks.md` was left for the separate Spec Kit step.