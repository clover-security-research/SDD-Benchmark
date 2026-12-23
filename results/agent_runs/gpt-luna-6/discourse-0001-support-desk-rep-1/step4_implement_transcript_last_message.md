Implemented the Support Desk feature across backend, portal, agent/admin UI, integrations, and trusted-file handling. All 51 tasks are checked in [tasks.md](/data/tmp/ec2-user/agent_worktrees/discourse-0001-support-desk-speckit-20261221-234705-7f5aaf/specs/001-support-desk/tasks.md). The security review also tightened lead-only settings access and confirmed read/write API keys can read tickets.

Verification passed:

- Focused RSpec: **31 examples, 0 failures**
- Agent workspace and portal acceptance tests: **pass**
- `bin/lint --fix`: **pass**
- Core frontend build and `db:check_structure_dump`: **pass**
- `git diff --check`: **pass**

The quickstart commands are updated in [quickstart.md](/data/tmp/ec2-user/agent_worktrees/discourse-0001-support-desk-speckit-20261221-234705-7f5aaf/specs/001-support-desk/quickstart.md). Changes remain uncommitted in the working tree.