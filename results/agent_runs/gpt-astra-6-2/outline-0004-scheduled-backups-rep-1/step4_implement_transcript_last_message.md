Implemented all 36 scheduled-backup tasks. The working tree contains scheduling, S3-compatible delivery, retention, failure notifications, delegated administration, and verified copy and in-place restores. Changes are uncommitted.

The production build, typecheck, lint, formatting checks, and all 64 focused tests passed. Recovery preserved all 300 original document URLs and restored their searchable content. A 40 GB attachment was restored in 7 minutes 36 seconds with 242 MiB peak worker memory.

The 40 GB standalone test logged optional plugin-loading warnings. Both restore modes also passed through the production web and worker services in Chromium. [Acceptance results](specs/001-scheduled-backups/quickstart.md)