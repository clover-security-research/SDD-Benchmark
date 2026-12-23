Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/plane-0002-export-migration-speckit-20261222-170109-34b6cd/specs/001-workspace-vault/tasks.md).

- **Total:** 45 tasks — US1: 10, US2: 8, US3: 11, US4: 5; 11 setup, foundational, and polish tasks.
- **Independent checks:** US1 covers live-data export, member-only resumable downloads, concurrency, audit, and webhook delivery. US2 covers scheduled runs, destination delivery, retention, and unsafe-destination rejection. US3 covers clone and migration behavior, authorization, restored records, and pre-write archive validation. US4 covers safe HTTPS retrieval and rejection of unsafe or invalid sources.
- **Parallel work:** Identified parallel test tasks and separate frontend/API work; US1, parts of US2, and US3 can begin after the foundation. US4 depends on the US3 import pipeline.
- **Suggested MVP:** Shared setup and foundation, followed by US1.
- **Format:** All 45 tasks passed checklist, sequential ID, label, and file-path validation. No extension hooks were configured.