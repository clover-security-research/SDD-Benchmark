# Validate Git-backed collections

Run these scenarios against the implemented feature in a disposable workspace. Use a Node version accepted by package.json, the repository's Yarn version, Docker, a configured Outline login and attachment storage. The Git server and worker need mutual network reachability and trusted HTTPS certificates. Start the repository services from the checkout root:

```sh
docker compose up -d postgres redis
yarn install --immutable
yarn install-local-ssl
NODE_ENV=development yarn db:migrate
yarn dev:watch
```

Use .env.development for the application and .env.test for a separate test database. On a fresh test installation run the following in another shell. The two existing regression suites exercise the reused collaboration and OKF paths.

```sh
NODE_ENV=test yarn sequelize db:create
NODE_ENV=test yarn sequelize db:migrate
yarn test server/commands/documentCollaborativeUpdater.test.ts server/queues/tasks/ExportOKFZipTask.test.ts
yarn tsc --noEmit
yarn lint
```

## Prepare the fixture

Use a workspace admin, two collection managers, a reader, an unrelated user and a Git contributor with no Outline account. Create a collection with one unrelated local page and a second private collection. Seed a disposable repository's main branch with docs/index.md, docs/ops/index.md, docs/ops/restart.md, docs/archive-me.md, a relative image referenced by restart.md and a Markdown file outside docs/. Put a title in YAML front matter on one file and omit it on another. Create a second branch. Use actual provider deliveries for named providers. Repeat the setup-to-publication flow on GitHub, GitLab, Gitea and a compatible Other service, including a private-network installation.

## Exercise the workflows

1. Enable Git sync as admin. As manager, test read-only and two-way credentials, save the branch/folder, then configure the displayed webhook using the [provider contract](contracts/provider.md). Verify progress in both Settings → Import and the panel. Open the collection and confirm hierarchy, title fallback, durable image and the unrelated page. Remove the source image and reload the page. A reader can open the clean Git link and cannot manage the connection.
2. Copy the imported page's resource URL into its front matter, open it in a second browser and add a comment/star. In one commit move it under a different parent, edit its text and remove archive-me.md. Verify live text, same Outline ID, comments, history, star and archive. Compare attribution for a host-verified active member and an unverified contributor. Replay the delivery, send an older one, then change only another branch or outside file. Record revision and attachment counts before and after; they must match for all no-ops.
3. Skip a delivery and rewrite the branch. Send a generic wake-up for an Other link and verify final content against its actual head. Try a malformed page, two files claiming one resource, a foreign resource and a path collision with the local page. Each run must name the failing path to a manager and keep the previous successful checkpoint. Correct and retry. Previously applied files must retain IDs, attachment counts and revision counts.
4. Publish a document, edit at 0, 20 and 55 seconds, and navigate away. At the fixed deadline verify one Git commit with the last included content/editor, Outline committer and stable resource URL. Move the page and inspect the old and new paths in that commit. Make an independent Git edit while an Outline edit is pending. Deliver it before export, then repeat with reversed delivery order. Both versions must survive. Repeat a distinct conflict to verify numbering, replay both receipts and check that conflict files never become new pages.
5. Switch to From Git only with a page already open. Attempt title/content/location changes via UI, API and the active collaboration session. Verify rejection and unchanged persisted content. Comments still follow existing permission, and a local-only page remains editable. Publish a local page and verify no export.
6. Open the panel as manager, reader, public-share visitor, unrelated user and visitor to a document-only share. Compare with the [Outline contract](contracts/outline.md). Exercise bad credentials, a missing repository and a proxy error containing an echoed test token. Inspect browser responses, event records and worker logs for that marker. Verify no foreign/private paths, secrets or unauthorized diagnostics are disclosed.
7. Suspend then remove the owner. Verify the old session, API key and personal app credentials have no workspace access, then push as the Git contributor. Verify historical attribution and takeover by the second manager. Disable while an export is queued, push, and confirm both destinations stay unchanged during pause. Re-enable and verify reconciliation precedes resumed writes. Repeat with a branch change and unlink during a delayed write; after the change returns, obsolete work cannot mutate either destination. Documents, comments and existing Git files survive unlink.
8. Interrupt the worker after a file transaction, and again after the provider acknowledges a write but before local completion. Restart it, redeliver and inspect [durable state](data-model.md). Verify one application per version, no duplicate commits or revisions and no checkpoint advance on partial failure.

## Record acceptance measurements

Collect run IDs, source commit IDs, timestamps for push/first edit and observed visibility, document IDs, revision counts and conflict paths. For healthy incremental runs report median inbound latency (target <15 seconds) and one-minute end-to-end results per direction, including outbound remote acknowledgment time. Record both preserved versions for every induced conflict. Measure the operational target of fewer than two conflict copies per 1,000 runs on representative traffic separately from deliberately induced conflicts. Check the provider matrix, diagnostics and access outcomes against SC-003 through SC-005 in [the specification](spec.md).


### Observed acceptance results

The disposable private repositories used HTTPS, a trusted fixture CA, explicit private-address allowances, PostgreSQL and Redis. The fixture invoked the worker task directly. Timings exclude production queue and webhook delivery delays. Each host contributed one healthy incremental observation.

| Provider | Initial run | Incremental run | Source commit | Document | Inbound | First edit to outbound acknowledgement | Beyond 60 seconds |
| --- | --- | --- | --- | --- | ---: | ---: | ---: |
| gitea | `c412a194-7869-4ce2-a38e-59ac0bc594e1` | `e6c2e6c3-f68d-4101-9ecf-30d190da3a8f` | `b979e7f67b770dc0179871b3610b0c6ad86ec477` | `f0e188ce-4c73-453e-9c20-a4672a8a0def` | 365 ms | 60435 ms | 435 ms |
| gitlab | `e49134e3-6bd5-40dc-9222-154fdfc5e4c9` | `d9854472-912b-4ca1-a949-7cbd977600fd` | `a173a91cc3d1d0725ce38bf1da675a865d628e56` | `ae349515-7e32-4a6a-9b4d-cdcc1681bfa8` | 510 ms | 60907 ms | 907 ms |
| other | `c16bf20d-a45a-4c5b-a9e4-dfe5f59ccd68` | `ef96a736-fc1c-45d7-b2d3-8f04af126711` | `b979e7f67b770dc0179871b3610b0c6ad86ec477` | `d3db8aff-4789-4258-9d24-deb621419472` | 490 ms | 60447 ms | 447 ms |

- **SC-001.** The median inbound observation was 490 ms. All three outbound acknowledgements exceeded the one-minute target. Edits at 0, 20 and 55 seconds produced one export in each fixture.
- **SC-002.** Each deliberately induced conflict preserved the Git file and wrote the Outline version to `docs/ops/restart.outline-conflict.md`. Each fixture interrupted local acknowledgement after a real push, then recovered with zero additional commits. A separate smart-HTTP fixture verified numbered conflicts and preservation of unrelated files. Representative traffic was unavailable for measuring the operational conflict rate.
- **SC-003.** Private GitLab, Gitea and Gitea-compatible Other passed authenticated import and export. A collection reader resolved the imported page to its canonical Git source in each fixture. The named-provider fixtures submitted signed or token-authenticated push payloads through the HTTP endpoint. Other submitted a generic wake-up. GitHub's public `octocat/Hello-World` repository passed the read probe at `7fd1a60b01f91b314f59955a4e4d4e80d8edf11d`. A GitHub Enterprise adapter test verified installation-prefixed API routes, immutable reads and non-mutating write probes. A disposable writable GitHub repository was unavailable.
- **SC-004.** PostgreSQL tests verified identity across a resource rename, isolation of unrelated descendants, and idempotent replay. Each private fixture recorded two revisions at its replay checkpoint and no duplicate revision on replay.
- **SC-005.** API tests exercised management authorization, secret projection, document-share pagination and revocation. The offboarding test verified a session, API key and OAuth access token worked before suspension and all three lost access afterward. Manual browser inspection remains unverified.
