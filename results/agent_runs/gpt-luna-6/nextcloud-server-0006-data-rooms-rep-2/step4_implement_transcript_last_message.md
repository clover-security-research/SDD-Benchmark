Implemented the Data Rooms app scaffold, persistence, room and visitor access flows, document controls, activity/webhooks, Vue interface, and automated test files.

Validation results:

- Frontend tests passed: 7 files, 8 tests.
- `npm run build` passed, including post-build steps.
- Lint completed with 0 errors and 61 warnings.
- The app is now included by the repository’s `.gitignore`.

Four tasks remain unchecked in [tasks.md](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0006-data-rooms-speckit-20261222-152522-575d6e/specs/001-data-rooms/tasks.md): T001 needs deployment and maintainer confirmation; T060’s backend suite could not run because PHP and PHPUnit are unavailable; T061 needs a live Nextcloud 36 instance; and T062 could not verify autoloading because PHP and Composer are unavailable. The [quickstart validation record](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0006-data-rooms-speckit-20261222-152522-575d6e/specs/001-data-rooms/quickstart.md) records these limits. The build used Node 22/npm 10, below the repository’s declared Node 24/npm 11 requirement.

Because this feature spans several subsystems, repository guidance recommends maintainer discussion before a PR. No commit or push was made.