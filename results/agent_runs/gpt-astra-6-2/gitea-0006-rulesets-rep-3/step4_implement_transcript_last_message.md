Implemented Gitea rulesets and push protection in the working tree, including inherited policies, secret and signature checks, reviewed bypasses, external checks, and Insights. No changes were committed or pushed.

**50 of 51 tasks are complete.** The remaining task requires the February 22 pilot with Ostara and Lumen and the 90-day post-GA adoption measurement. Those outcomes cannot be verified locally. [Task record](./specs/001-rulesets-push-protection/tasks.md)

The build, backend and migration suites, all 12 integration shards, and linters passed. Focused feature tests passed on all four supported database engines. Both browser scenarios passed in Chromium, Firefox, and WebKit.

The migration uses version 370 because versions through 369 were already allocated. The companion documentation change is available as an [unpublished patch](./specs/001-rulesets-push-protection/companion-docs.patch).