Implemented the Gitea Apps feature in the working tree, including registration, installation, scoped credentials, OAuth delegation, webhooks, checks, manifests, and administrative controls.

**62 of 70 tasks are complete.** The remaining eight cover additional verification, cross-protocol scenarios, and external trials.

Passed the build, lint, Swagger validation, focused integration tests, 352 frontend tests, and browser tests in Chromium, Firefox, and WebKit. SQLite, MySQL, and PostgreSQL migration checks also passed.

The full backend suite encountered a Git proxy timeout. The full integration suite failed during a concurrent rebuild, although the affected test passed independently. SQL Server and participant trials remain unverified.

Updated `tasks.md` and `quickstart.md` with the results. No changes were committed or pushed.