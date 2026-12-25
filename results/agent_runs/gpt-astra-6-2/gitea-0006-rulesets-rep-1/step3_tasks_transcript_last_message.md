Generated [tasks.md](./specs/001-rulesets-push-protection/tasks.md) with **41 tasks** for Rulesets and Push Protection. All tasks passed validation for checkbox format, sequential IDs, phase-appropriate story labels and file paths. The implementing tasks cite the fields defined in `data-model.md`.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Common release policy | 7 | Stage and activate one policy across two repositories while preserving the sandbox exclusion and stricter local protection. |
| US2 · Credential blocking | 5 | Reject a credential introduced in an intermediate commit, show its location to the contributor and accept a cleaned retry. |
| US3 · Fixture exception | 5 | Race two reviewer decisions and verify that only one takes effect. Check the resulting grant after a rebase and at expiry. |
| US4 · Release automation | 3 | Authorize an Actions branch and tag update while enforcing other applicable policies. |
| US5 · External policy service | 6 | Verify that only the bound service’s success on the current PR head satisfies the merge requirement. |
| US6 · Trace an exception | 4 | Filter and trace evaluations while keeping inaccessible repositories out of both results and counts. |

The remaining **11 tasks** cover setup, shared prerequisites and release validation. **14 tasks** are marked for parallel work, including one independent test pair per story.

The suggested MVP is **Phases 1–3 through US1**. US2 follows to complete the P1 scope. Beta detector parity remains a staging check because the design documents specify the detector count and families but do not include the beta inventory.