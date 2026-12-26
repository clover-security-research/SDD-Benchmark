Implemented Git Sync for GitHub and GitLab. The backend, web and admin interfaces, migration tooling, and tests are in the working tree. Changes are uncommitted and unpushed.

**58 of 60 tasks are complete.** All 58 backend tests and six frontend tests passed. The production build, repository checks, and locale parity checks passed. Django applied the migration to an empty database and reported no migration drift.

Two tasks remain open in [tasks.md](specs/001-git-sync/tasks.md):

- **T059** requires live provider installations, a private CA, and an externally reachable deployment to measure setup and delivery latency. Local fixtures verified outage recovery, replay, permissions, and pause/resume.
- **T060** requires the 1.17 retirement gate and verified archive restoration across all 214 source workspaces. The legacy tables remain in place.