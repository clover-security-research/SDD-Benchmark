Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/zulip-0001-compliance-export-ediscovery-speckit-20261222-200352-9825de/specs/001-compliance-export/tasks.md).

There are **33 tasks** total: US1 has 4, US2 has 5, US3 has 6, US4 has 6, US5 has 3, and US6 has 6. The other 3 are setup and polish tasks. All task IDs are sequential, and every task passes the required checklist format check.

**Independent test criteria**

- **US1:** Verify an assigned non-owner can use compliance features without gaining administrative powers; ungranted members and disabled realms are denied.
- **US2:** Verify held evidence survives deletion and retention cleanup until every overlapping hold is released.
- **US3:** Verify scoped exports include required content and import correctly; empty scopes complete, while missing source data yields an incomplete job.
- **US4:** Verify webhook and S3 delivery, retries, visible failures, and recovery of failed schedule intervals.
- **US5:** Verify job inspection, short-lived downloads, deletion, link invalidation, authorization, and cross-realm privacy.
- **US6:** Verify credentials are compliance-scoped, routine polling is excluded from ordinary listings, and substantive actions appear in the audit export.

Parallel test work is identified for US2, US3, US4, and US6. The suggested MVP is **US1**, after setup task T001. No extension hooks were registered.