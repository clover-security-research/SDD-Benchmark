The access-request feature is implemented in the working tree, with **47 of 51 tasks checked** in [tasks.md](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0001-access-requests-speckit-20261222-103832-eb005f/specs/001-access-requests/tasks.md). No commit was created.

The work covers request, decision, public status, folder rules, admin settings, notifications, expiry, Activity, audit, metrics, and Files UI flows. Signed-out `/f/{fileid}` links now go directly to the public request flow, preserving the item target.

**Validation:** `npm run build` succeeded; 16 focused frontend tests passed; frontend lint, PHP syntax checks, XML parsing, and `git diff --check` passed. PHP unit tests and live Nextcloud validation could not be run: PHPUnit and a running Nextcloud 36 instance are unavailable here.

**Still incomplete:** T016 (out-of-office last-modifier decider handling), T025 (scoped private-network identity verification), T034 (federated requester status email delivery), and T051 (live-instance scenarios). I left these unchecked rather than claim they were completed.