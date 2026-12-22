# Validation quickstart

Run against the implemented feature in a provisioned Zulip development checkout. Use a supported sandbox mail/queue setup, an eligible test realm, administrator, two members with different access, a guest and a browser with no Zulip session. Serve deterministic feed fixtures from an operator-approved test host. Use only disposable fixture credentials. Enable GA support for the OPML checks.

```bash
./tools/provision
./tools/run-dev
```

Use the normal development server and queue workers. Run the feature-specific Django suites below once they are added with the planned module names, along with web and static checks.

```bash
./tools/test-backend zerver.tests.test_channel_feeds zerver.tests.test_feed_links
./tools/test-js-with-node
git diff --name-only --diff-filter=ACM HEAD -z | xargs -0 -r ./tools/lint
```

| Scenario | Procedure and expected outcome |
| --- | --- |
| Preview and initial delivery | For each supported format, open **Add feed** from a channel menu with a five-item fixture. Preview three rendered entries and confirm no posts. Save and confirm three Feed Bot posts. Add one item and confirm exactly one arrival within the interval plus one minute. Repeat with zero items, two items and missing item identifiers. |
| Poll and recovery | Use a controlled clock in backend tests. Return 304, then eleven new items, then repeat the same response with concurrent worker attempts. Expect no posts on 304, ten items plus one notice on overflow and no duplicate deliveries. Return three failures, advance the streak seven days and confirm one updated notice and auto-pause. Resume and verify a fresh streak. |
| Ownership and movement | Deactivate the creator. From a distinct destination subscriber account pause, change source, resume and move the feed to an eligible channel. Confirm retained history, current recipient filtering and continued delivery. Restrict the destination and confirm it receives no posts until restored or corrected. |
| Fetch and credentials | Test allowed redirects, failed redirects, timeout, large response and a non-feed page. Validate the limits in the [management contract](contracts/management.md). Verify preview and worker policy for an operator-approved company host. Check settings, event payloads, diagnostics, audit entries, proxy/application logs and export for fixture-secret absence. Verify blank edit retains credentials and cross-origin changes require replacement. |
| Reader access and continuity | Copy links for a channel, topic, mentions, starred, DMs, group DMs and compound search using member and guest accounts. Compare Atom and JSON to each viewer's current narrow in a sessionless client. Test unsigned public links, edit/delete, archive/unarchive, whole-topic moves/merges and old-name reuse. |
| Conditional reads and revocation | Poll with a saved ETag, then remove access and repeat the conditional request. Confirm an empty feed with a fresh validator, or 404 for a public link whose channel lost web-public status. Restore access, reset links and then deactivate/reactivate the account. Previously revoked links return 404. |
| OPML and migration | Round-trip a Zulip export and import generic OPML. Verify channel mapping and fallback, duplicate reporting, whole-document rejection on invalid input and paused rows awaiting replaced secrets. On RSS integration help confirm eligible bot users see the migration action and that opening or previewing the form leaves the old poller and chat untouched. |
| Release and UX | Toggle server and plan availability and confirm consistent behavior for UI, API, reader links and dispatch. Exercise keyboard focus, narrow viewport, long translations, color themes and error states using the repository UI testing rules. |
| Load and telemetry | Seed 300 five-minute sources and 300 readers of a stable view on a provisioned environment. Poll readers each minute and measure p95 reads and dispatch lag against SC-003. Check render reuse, items per day, finite failure categories and active feed counts. Use design-partner sessions for SC-002 and compare eligible adoption, reuse and RSS ticket baselines through GA plus 90 days for SC-004–005. |

Example sessionless request after copying a link into a shell variable without recording its value in shell history.

```bash
curl -sS -D /tmp/zulip-feed-headers "$zulip_feed_url"
curl -sS -i -H "If-None-Match: $zulip_feed_etag" "$zulip_feed_url"
```

Set `zulip_feed_etag` to the returned validator including its quotes. Expect 304 when the authorized representation remains the same. See the [reader contract](contracts/reader.md) for authorization-dependent outcomes.
