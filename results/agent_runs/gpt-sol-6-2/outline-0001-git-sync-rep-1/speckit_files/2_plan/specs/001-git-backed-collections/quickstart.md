# Validate Git-backed collections

Use a supported Node version from `package.json`, Yarn, Git, PostgreSQL, Redis and Outline attachment storage. Prepare the usual Outline development environment and a reachable HTTPS test repository with a `docs/` folder, nested folders, OKF title front matter and a relative image. Use one collection manager, one regular reader and a Git contributor without an Outline account. Keep a public share URL for the collection.

After implementation, run from the repository root:

```bash
yarn install
yarn db:migrate
yarn dev:watch
```

Run focused suites with `yarn test <path-to-collocated-test>`, then `yarn tsc` and `yarn lint`. Exercise provider push verification, worker retries, transport limits and policy boundaries in the integration fixtures.

| Scenario | Steps and expected outcome |
|---|---|
| Setup | Test a bad token and inspect the inline error. Test the valid credential, save, configure the returned webhook and watch import progress. Check hierarchy, title, image and the status badge. Repeat for all four provider choices, including an approved private fixture |
| Inbound | As the external contributor, push an edit, a unique resource URL rename, a deletion and an out-of-scope edit. Observe updates in an open editor, identity preserved across the rename, and archival only for the confirmed deletion. Check “via Git” and repeat with a verified identity. Deliver duplicate, delayed and incomplete pushes, then force-push the branch and verify convergence |
| Images | Push a broken image. Verify Markdown remains and run status shows a safe warning. Verify oversized bodies and disallowed redirect destinations are rejected within resource bounds |
| Outbound | Publish, edit repeatedly and move a page. Check the latest OKF, resource URL and Git author and committer. Verify move effects for descendants, per-document throttling and no echo revisions. Simulate a remote acceptance followed by a worker crash and verify retry does not publish again |
| Conflicts | Change the destination in Git before publishing an Outline move. Pre-create the default conflict filename and verify both versions survive with a new copy and a notice. Deliver a push for the conflict commit and confirm the copy does not create a document |
| Lifecycle | Compare manager, reader and public views with a private repository and a failed run. Check seeded credentials are absent from logs and reader output. Switch to inbound-only with an editor open, suspend the link owner, take over, retry, then disable and unlink while work is queued. Verify blocked writes and preserved documents |
| Baselines | Switch branch or folder and reimport. Verify old-scope documents remain and inspect the new baseline. Replay stale work and confirm it has no effects |

Measure receipt/save to counterpart visibility using run timestamps and probes. Compare p95 and median inbound latency with the spec, count conflict copies per 1,000 completed syncs, and track first-attempt setup completion, linked collections and daily inbound and outbound commits during beta.

See [interface contracts](contracts/git-sync.md) and [state transitions](data-model.md).
