Implemented all 39 scheduled-backup tasks and left the changes uncommitted in the working tree. The feature supports scheduled and manual backups to S3-compatible storage, retention, failure notifications, archive verification, and selective recovery in place or into a new collection.

All 135 focused tests passed. The production build, TypeScript check, and formatting checks passed. Lint completed with warnings and zero errors.

Three 134 MB backups had a median duration of 7.988 seconds. A 40 GB restore completed in 355 seconds with peak sampled memory of 239.6 MiB. Storage validation used a local S3-compatible service. Production customer IAM and hosted billing integration remain rollout checks. [Validation results](./specs/001-scheduled-backups/plan.md)