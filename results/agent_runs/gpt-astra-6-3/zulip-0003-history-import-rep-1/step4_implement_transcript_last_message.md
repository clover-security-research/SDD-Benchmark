Implemented the history-import feature in the working tree, including backend APIs, migrations, provider adapters, approval workflows, background processing, settings UI, and documentation.

**36 of 57 tasks are marked complete.** The remaining tasks include broader integration coverage, provider-specific behavior, and large-scale performance validation.

Verification passed for 40 focused backend tests, the full Node suite, browser tests, TypeScript, mypy, and changed-file lint excluding Gitlint. The 118 GB load trial and million-message benchmarks remain unverified.

I recorded the validation results and outstanding work in `specs/001-history-import/quickstart.md`. No changes were committed or pushed.