Implemented the core message-review feature in the working tree, including database migrations, moderation APIs, reviewer and sender interfaces, classification, notifications, and documentation.

**38 of 62 tasks are marked complete.** The remaining tasks include additional integration coverage, notification behavior, native-client coordination, and partner rollout verification.

Verification passed:
- 69 targeted backend tests
- Full Node test suite
- Python and TypeScript type checks
- Migration consistency and lint checks, excluding Git lint because `upstream/main` is unavailable

The feature remains disabled by default. Outstanding work and verification details are recorded in `specs/001-message-review/quickstart.md`.

No changes were committed or pushed.