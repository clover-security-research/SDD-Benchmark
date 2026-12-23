# Quickstart: Git-Backed Collections Validation

This guide is for validating the implementation after the separately run task and implementation steps add the feature. It focuses on end-to-end behavior, with focused Vitest tests before manual UI checks.

## Prerequisites

- Use a supported Node.js version from `package.json` and Yarn from the repository root.
- Start PostgreSQL and Redis with the normal Outline development configuration.
- Configure Outline's required environment and storage settings.
- Prepare an HTTPS Git repository with a test branch and a `docs/` folder containing Markdown, YAML front matter, an `index.md`, and one image.
- For private-network validation, expose a disposable Git smart HTTP fixture on an RFC1918 address and verify that loopback, link-local, and metadata endpoints are rejected.

## Start the application

```bash
yarn db:migrate
yarn dev:watch
```

Open the local Outline instance in a browser and sign in as a workspace admin and a collection manager. For repeatable provider-independent verification, use the local Git HTTP fixture and send provider-shaped payloads from the test helpers.

## Focused automated scenarios

The implementation should add collocated test files at the paths below. Run only the relevant file while developing:

```bash
yarn test server/routes/gitWebhooks.test.ts
yarn test server/commands/gitSyncer.test.ts
yarn test server/commands/gitLinkCreator.test.ts
yarn test app/scenes/Collection/components/GitSyncPanel.test.tsx
```

Expected coverage and outcomes:

1. **Connection and initial import**: test a valid HTTPS Git remote; save a Two-way link; verify the queued initial run imports front matter title, folder nesting, folder `index.md`, and images from the same commit. The collection shows the canonical repository and branch.
2. **Webhook validation and ordering**: GitHub, GitLab, Gitea, and generic Other deliveries with valid signatures/secrets enqueue one idempotent run. Invalid signatures, malformed payloads, and other branches do not mutate documents. Two rapid deliveries process in sequence, and a duplicate delivery creates no duplicate work.
3. **Inbound identity and authorship**: edit and move a Markdown file carrying a valid resource reference; verify the same document UUID retains revision history and related links. Match commit author email case-insensitively; otherwise verify the link owner is the actor and Git author is shown as origin metadata.
4. **Inbound removal/conflict**: remove a file with no Outline-only edits and verify it is archived. Add an Outline-only edit before removal and verify the local version remains with a conflict run.
5. **Outbound changes**: create, edit, and move documents in Two-way mode; fetch the remote branch and verify OKF output, stable resource references, file moves, author/committer identities, and debounce behavior. Change the remote file after its base commit and verify the remote content plus adjacent conflict copy are preserved.
6. **Read-only and authorization**: verify From Git only rejects writes through both the UI and authenticated RPC/API paths. Verify non-managers cannot create, update, take over, or unlink a link.
7. **Settings and lifecycle**: turn workspace Git sync off as an admin; verify new links are rejected while existing links remain inspectable and unlinkable. Take over a link whose former owner is inactive, unlink it, and verify queued and new work cannot mutate the collection.
8. **Secrets and network bounds**: assert database credentials are encrypted and API/public-share presenters omit token and webhook secret. Assert diagnostics redact URL credentials and sensitive response headers. Verify oversize content, traversal paths, unsafe redirects, loopback/link-local targets, and metadata endpoints stop before document mutation.

## Manual UI and public-share walkthrough

1. In workspace security settings, verify Git sync is on by default. Turn it off and confirm a collection manager cannot create a link; turn it back on.
2. Open a managed collection, connect the fixture repository, choose a branch/folder/direction, and run the connection test. Save the link and wait for the first import to finish.
3. Open a linked document and confirm its Git source and read-only state when direction is From Git only. In Two-way mode, edit a document and check the remote commit author and `Outline` committer.
4. Open the collection sync panel as a reader and verify repository, branch, last successful commit/time, recent run states, and safe error details. As a manager, verify the webhook URL is available and copyable.
5. Open a public collection share and confirm it shows only the safe repository URL, branch, commit/time, and Open in Git link. Confirm it does not expose runs, webhook URL, owner details, credentials, or diagnostics.
6. Unlink the repository and confirm the Git status is removed, future webhook deliveries are rejected/ignored, and all collection documents remain available.

## Completion checks

- All focused Vitest files above pass in the implementation branch.
- Each successful sync has a persisted run and updates its successful commit/time only after document/repository writes complete.
- The median inbound push path is under 15 seconds in the fixture environment; routine cross-side changes meet the spec's 60-second target under representative worker load.
- Review [the interface contract](contracts/git-sync.md) and [the data model](data-model.md) against the implemented schemas and public projections.
