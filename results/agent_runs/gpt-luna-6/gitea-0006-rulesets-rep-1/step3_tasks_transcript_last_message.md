Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/gitea-0006-rulesets-speckit-20261222-024141-80e278/specs/001-rulesets-push-protection/tasks.md).

- **41 tasks**: 2 setup, 4 foundational, 33 across user stories, and 2 polish tasks.
- **By story**: US1 7, US2 5, US3 8, US4 6, US5 7.
- **Independent test criteria**: US1 checks targeting, Evaluate/Active behavior, and inherited policy; US2 checks ref and merge rules, statuses, signatures, and bypass actors; US3 checks secret blocking and the request/approval lifecycle; US4 checks external-check results, bounds, stale heads, and Actions bypass; US5 checks insight records, filters, access, redaction, and retention.
- **Parallel work**: Setup tasks can run together; several API/UI, enforcement, scanner/bypass, and insights tasks can run in parallel once their prerequisites are met.
- **Suggested MVP**: Complete setup and foundation, then US1.
- **Format check**: All tasks have sequential IDs, valid checklist format, story labels where required, and file paths. No extension hooks were configured.

I generated the task document only; implementation tests were not run.