Implemented the Releases and Public Changelog feature across the API, management UI, public pages, widget, subscriptions, migrations, translations, and tests. All 53 tasks are marked complete in [tasks.md](/data/tmp/ec2-user/agent_worktrees/plane-0005-releases-changelog-speckit-20261222-200351-73696f/specs/001-releases-public-changelog/tasks.md).

Validation passed: 32 release/changelog tests, web and Space builds and type checks, lint and formatting checks, translation sync, Django system check, and migration consistency. The full API run had 1,740 passes and one audience-deletion regression; I fixed it and the rerun of all 32 feature tests passed. The full API suite was not rerun after that fix.

No commit or push was made.