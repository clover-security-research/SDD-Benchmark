Implemented the moderation appeals feature in the working tree, including decision capture, filing, evidence, restricted access, independent review, remedies, notifications and reporting.

**Validation passed**
- Frontend build and changed-file lint
- 17 focused Rails examples, including Chromium coverage
- 208 related regression examples
- Two QUnit tests

A broader regression run passed 763 of 764 examples. One SSO test failed because the local Ruby environment lacks `CGI.parse`.

**64 of 67 tasks are marked complete.** The remaining checks require live identity providers, comprehensive accessibility verification and future partner cohort measurements. These are documented in `tasks.md` and `quickstart.md`.

All changes remain uncommitted and unpushed.