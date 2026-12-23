Implemented all 44 tasks and marked them complete in [tasks.md](/data/tmp/ec2-user/agent_worktrees/discourse-0002-community-links-speckit-20261222-001058-354e89/specs/001-community-links/tasks.md). The work includes the persistence and protocol layers, link and bridge lifecycle, event delivery, identity and moderation, media handling, and admin UI. I also updated the quickstart.

**Checks:** `pnpm build`, targeted ESLint, Prettier, and `git diff --check` passed. The type check could not complete because Ember’s content mapper could not launch `node`. Ruby lint and specs could not run because Ruby is unavailable in the environment.

Changes remain uncommitted in the working tree.