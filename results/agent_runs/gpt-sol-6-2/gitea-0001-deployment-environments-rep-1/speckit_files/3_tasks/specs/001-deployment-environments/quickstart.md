# Validation Quickstart

Run this guide against a build containing the implementation. Use the repository's Go and pnpm versions, Git LFS for integration tests, SQLite locally, a compatible registered Actions runner, and a disposable repository. Set up the dedicated audit key and independent append-only checkpoint archive before enabling the setting in [the interface contract](contracts/interfaces.md). Create a repository admin, a requester, two independent reviewers with write access, and a user with audit access. Assign one reviewer through both a user entry and a team.

```sh
make deps-frontend
make build
make test-migration
make test-integration
make test-e2e
./gitea web --config /absolute/path/to/test-app.ini
```

Use fresh test secrets and variables with harmless distinct marker values. Workflow steps should assert equality and exit on mismatch without printing values. Add repository and organization values of the same names to exercise precedence.

| Scenario | Run and verify |
|---|---|
| Rollout and isolation | With support disabled, push jobs with and without a target. The targeted job shows a denial and the ordinary job succeeds. Enable support and create staging and production. Run jobs targeting each and an untargeted sibling. Each sees only its expected overlay. An unknown target and a fork PR cannot receive environment values. |
| Review and wait | Restrict production to a test branch or tag and require two votes and a wait. On an allowed ref, check the review context and first-deployment indication. Have the requester attempt approval, then approve twice as the overlapping reviewer. The remaining quorum is one. Add the second review. No runner task is delivered until the deadline also passes. Repeat with the timer already elapsed before the second vote. |
| Denial, rejection and batch | Use an unmatched ref and confirm denial before notifications. Reject another pending attempt and try a late approval. Batch-select an eligible deployment and a closed or ineligible deployment and verify distinct results. Repeat for two jobs in the same run to establish independent holds. |
| Change while held | Remove a qualifying reviewer or their repository write access before release and check remaining quorum. Change protection rules and verify the old evaluation cannot release the job. Delete another target during a hold and verify its attempt remains in history. Restart the service during a wait and verify the persisted deadline still controls release. |
| Retry and comparison | After a successful baseline, confirm the next review shows its diff. Force a deployment step to fail after approval. Retry the same job and verify eligible carried votes and elapsed wait. Retry after a policy change and confirm fresh evaluation. Repeat with a retry requester who previously approved and verify their vote is excluded. |
| Audit and measurement | Filter the audit family and reconstruct sampled attempts, including initial ref decision, who approved, retry provenance, wait and terminal result. Replace and remove a secret and confirm only its key and operation are visible. Verify an export against a trusted checkpoint, then remove or edit a covered event in a disposable copy and confirm verification fails. Compare environment counts with submitted attempts. |

Capture the measured hold time of each pilot attempt and confirm every protected production start has a recorded evaluation. Ask pilot reviewers to locate the commit and diff and submit a decision without assistance, and record the first-attempt completion rate against the 90% target. Use controllable time in automated tests for timer ordering and semantic Playwright locators for the review flow.
