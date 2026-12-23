# Quickstart: Git-Backed Collections

This guide validates the feature after implementation. It uses the repository’s existing local Outline stack and a test Git server reachable from the worker. See [the API contract](./contracts/git-sync-api.yaml) for request/response shapes and [the data model](./data-model.md) for persisted state.

## Prerequisites

- Supported Node.js version, Yarn dependencies installed, PostgreSQL and Redis available.
- Git installed in the worker runtime, not only on the developer machine.
- Outline server and worker services running with database migrations applied.
- A test workspace with one collection and a user who can manage that collection.
- A disposable HTTPS Git repository with a selected branch, a `docs/` folder, and permission to push for two-way tests. Use a private Git host for the private-network scenario.

## Prepare a fixture repository

In a disposable working directory, create an HTTPS-backed remote repository and commit this fixture:

```text
docs/
├── index.md
├── onboarding.md
└── images/
    └── logo.png
```

Give `docs/index.md` YAML front matter with a `title`, a parent-document body, and a relative image reference such as `images/logo.png`. Give `docs/onboarding.md` a distinct title and body. Push the selected branch before linking it.

## Apply schema and start services

```bash
yarn db:migrate
yarn dev:watch
```

Confirm the Git executable is available from the worker’s runtime environment. For isolated development, use a disposable Git server/repository rather than credentials from a production account.

## Validate initial link and import

1. As a collection manager, call `gitLinks.test` with the HTTPS repository URL, credentials, branch, `docs/`, and `two-way` direction.
2. Confirm success reports the tested operations. Try an invalid token and a missing branch; confirm errors show the operation and safe provider response but no credentials.
3. Call `gitLinks.create` with the validated configuration.
4. Confirm the API returns manager-only webhook setup details and a queued initial run. Inspect `gitLinks.runs` until it completes.
5. Open the collection and confirm `index.md` is represented as its parent, `onboarding.md` is nested correctly, and the image is an Outline attachment.
6. Confirm the run records the fetched commit and completion time and that reader/public collection presentation contains no credentials or webhook secret.

## Validate inbound updates and ordering

1. Add, edit, move, and remove files within `docs/`, then push to the selected branch.
2. Send the provider notification to the link webhook address. Repeat a notification and send notifications out of order.
3. Confirm the worker fetches canonical content, applies changes once, archives removed mapped documents, preserves a moved document’s ID/history/comments/stars/inbound links when `outline_id` is valid, and ignores pushes to other branches.
4. Keep a changed document open in another browser session during an inbound update. Confirm its content updates through normal collaboration events without reload.
5. Send an invalid provider signature and a generic notification containing commit IDs only. The invalid signature must be rejected; the generic signal must cause repository fetch and never apply its body as document content.
6. Remove a referenced relative image and push again. Confirm the document and other files still sync while the failed image is recorded as a warning.

## Validate outbound updates and conflicts

1. Edit and publish an existing Outline document, create a new document, and move a document in the linked collection.
2. Confirm one debounced commit per document contains Markdown, title front matter, `outline_id`, and the corresponding repository path; verify Git author and Outline committer identity.
3. In Git, change the same file after its last checkpoint, then edit the Outline copy before the inbound reconciliation runs.
4. Confirm the remote version remains untouched, the Outline version is written to a unique conflict-copy path, and the Outline document shows a conflict notice.
5. Repeat against a `git-only` link. Reads succeed, editor controls are read-only, and direct API mutation attempts are denied.

## Validate settings, permissions, and lifecycle

1. Confirm collection readers can inspect status and recent safe diagnostics but cannot create, update, take over, or unlink a Git link.
2. Confirm managers can update branch/folder/direction/credentials, take ownership, and unlink.
3. Disable Git sync at workspace level while work is queued. Confirm no new inbound/outbound content is applied; re-enable and confirm reconciliation resumes from the selected branch’s current state.
4. Unlink the collection. Confirm active work is canceled or ignored, credentials/secrets are cleared, run history remains, and collection documents remain available under their prior permissions.
5. Run a private-network Git server test and confirm no global URL allowlist/configuration change is required. Verify rejected redirect, loopback, link-local, and metadata destinations do not receive credentials.

## Focused automated validation

During implementation, add collocated Vitest coverage and run the focused files:

```bash
yarn test server/utils/GitRepositoryClient.test.ts
yarn test server/routes/api/gitLinks/gitLinks.test.ts
yarn test server/queues/tasks/GitSyncTask.test.ts
yarn test server/policies/document.test.ts
yarn test app/scenes/Collection/components/GitSyncPanel.test.tsx
```

The names above are proposed test locations and should match the final module layout. Expected outcomes are listed in each scenario above; this plan does not run tests or implement source changes.
