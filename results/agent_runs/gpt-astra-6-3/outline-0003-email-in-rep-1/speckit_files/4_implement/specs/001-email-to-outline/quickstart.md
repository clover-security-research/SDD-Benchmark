# Validation after implementation

Use a disposable checkout with supported Node, Yarn, Docker, a configured development .env, isolated test database, private storage, outbound test mailbox and reachable HTTPS inbound domain. Set database and Redis URLs to the local services. Use existing provider credentials and DNS access. Run database creation once on a fresh database.

```sh
yarn install
docker compose up -d postgres redis
yarn db:create
yarn db:migrate
yarn dev:backend
```

Run `yarn vite:dev` in another terminal. From a third terminal run the proposed feature suite and existing regressions.

```sh
yarn test server/routes/api/inboundEmail/inboundEmail.test.ts
yarn test server/commands/documentCreator.test.ts server/commands/documentUpdater.test.ts
yarn test server/converters/DocumentConverter.test.ts server/routes/api/comments/comments.test.ts
yarn tsc
yarn lint
```

## Acceptance runs

1. Start unconfigured and verify hidden controls. Follow each [provider walkthrough](contracts/providers.md) independently on fresh configurations. Time setup through first verified page, under ten minutes each. Exercise regional changes, inline boundary and larger stored mail, regional Mailgun and approved MinIO relay. With signed fixtures check 24-hour acceptance and older rejection, invalid signatures, wrong topic, altered recipient and unapproved destinations. Expect no untrusted fetch, credential disclosure or content change.
2. Create Operations and a second private collection with a log ending in a known paragraph. Set up an admin, manager, editor, viewer, guest and outsider. Check the [control matrix](contracts/application.md), including direct RPC denial. Pause workers after acceptance, rotate and resume. Repeat with address disable and workspace disable/re-enable. Old queued work and variants must drop. Check audit events and suppressed Reply-To while disabled.
3. Send distinct editor HTML and viewer text messages. Include a prefixed title, table, list, link, CID, expiring image, unavailable image and files at and above the limit. Verify published roots, attribution, unchanged viewer rights, copied image after expiry, file order, omissions and one receipt each. Test blank subject, failed checks, ambiguous From, suspended sender and enabler losing create rights. Compare original bytes on mobile.
4. Give the viewer read-only access to the log. Send to short and full suffixes while editing collaboratively. Inspect live content and reloaded Yjs state for both sections and the intervening edit. Verify date, preceding paragraph and destination receipts. Test missing, archived, deleted, foreign and unreadable IDs for identical source fallback. Malformed suffixes drop. Move the page and revoke access before confirmation. Replay saved original, image, preview and file links and inspect Recent messages for leaks.
5. Compare new comment, reply and mention headers across recipients. From a phone reply to a resolved thread with a signature and quoted history. Verify one clean reply, reopen, correct author and subscriber mail. Repeat via an authorized colleague. Check denied commenter, disabled commenting, deleted root and quote-only replies cause no mutation.
6. Race identical deliveries, repeat after commit and interrupt queue dispatch. Verify one effect per recipient, recovery and independent confirmation failure handling against the [state model](data-model.md). Inject four transient failures and verify three delayed retries. Advance time past 30 days and check diagnostics disappear, originals remain and replay adds nothing.
7. Compare provider counts and top drop reasons against distinct fixture recipients. Check redacted logs, median publication under 30 seconds and failures below 1% on representative valid traffic excluding deliberate fault injection. Require zero unauthorized reads and duplicate writes. Observe editor and viewer independently identifying sender and destination and a commenter completing the mobile flow unaided.
8. At GA +60 days measure active cloud teams with an enabled address divided by active cloud teams using the existing activity definition (target ≥25%). At GA +90 days measure email-origin replies divided by all replies in notification-enabled teams over the first 90 days (target ≥15%). Use durable origin data and daily aggregates.

## Implementation verification record

Local validation uses Node 22, Corepack Yarn 4, isolated PostgreSQL 16 and Redis 7, and a mocked mail transport. Staging bytes and page-owned objects reside in private PostgreSQL bytea columns. The intake transaction owns staging and the publication transaction binds extracted bytes and originals to contributions. No temporary public storage URLs are created. The normal attachment export path resolves only objects belonging to the authorized document. Workspace dates use UTC when no workspace time zone is available.

Observation dates for an April 6, 2027 launch are June 5, 2027 (address adoption) and July 5, 2027 (reply adoption). Collect daily snapshots and confirm the live cloud cohort, active-team definition and notification-enabled denominator before reporting either result.

### Local rehearsal

The integration suite runs against the additive schema with mocked task dispatch. It invokes the worker directly to simulate interrupted delivery, concurrent claims, first-editor initialization, live Yjs edits, retries, rotation, disabling and recovery. The rollback case leaves protected readers installed, disables ingress, processes outstanding work, checks an existing original, deletes the receipt and replays both provider and MIME identities. The provider fixtures exercise a signed SNS notification, signature tampering, the inline size boundary, regional origins, Mailgun storage responses, changed bindings and relay isolation.

For a deployment rehearsal, check backlog and oldest pending time on the primary before and after disabling intake. Sample only aggregate data.

```sql
SELECT state, count(*), min("receivedAt") AS oldest
FROM deliveries WHERE "finishedAt" IS NULL GROUP BY state;
SELECT status, count(*) FROM confirmations GROUP BY status;
SELECT day, metrics FROM "inboundMetrics" ORDER BY day DESC LIMIT 7;
```

The disposable local environment does not supply a public HTTPS domain, production-equivalent provider accounts, representative traffic, mobile participants or an external staging deployment. Live provider setup timing, a mobile usability study, production latency and error thresholds, and deployment rollback in staging remain unverified.
