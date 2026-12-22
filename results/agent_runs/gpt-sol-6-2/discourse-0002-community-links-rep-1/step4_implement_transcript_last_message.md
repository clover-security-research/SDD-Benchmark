Community Links is partially implemented. I marked 13 of 31 tasks complete in [tasks.md](/data/tmp/ec2-user/agent_worktrees/discourse-0002-community-links-speckit-20261208-155358-c22196/specs/001-community-links/tasks.md) and left the changes in the working tree without committing or pushing.

The changes include the off-by-default plugin, settings, protocol and receipt verification, destination-scoped HTTPS transport, persistence, and a read-only admin API. The end-to-end partnership, sharing, moderation, media import, and UI flows remain incomplete.

Three isolated protocol specs passed. Ruby syntax, YAML parsing, and `git diff --check` passed. Lint passed on an earlier set of files. The final lint run, database migration checks, full build, and two-site validation remain unverified.