Implemented Jenkins agent self-enrollment and left the changes uncommitted and unpushed. **40 of 42 tasks are complete.** [Task list](specs/001-agent-self-enrollment/tasks.md)

The WAR builds. All five feature unit tests and all 16 feature integration tests passed, including crash recovery. Real agents ran Freestyle and Pipeline builds. Native systemd restart and Kubernetes pod replacement both reused saved credentials.

Two tasks remain open:

- **T041.** All 300 enrollments completed within 17.005 seconds, meeting the 60-second target. The final p95 was 16.977 seconds against a 500 ms target. Windows service restart remains unverified. The full integration suite had two failures in 2,556 tests. The icon failure reproduced on the unmodified checkout. The job-deletion timing failure was intermittent on the feature revision.
- **T042.** The measurement procedure is documented. The May 2027 and post-LTS outcomes require future observation dates and partner data.

[Validation results and measurements](specs/001-agent-self-enrollment/quickstart.md)