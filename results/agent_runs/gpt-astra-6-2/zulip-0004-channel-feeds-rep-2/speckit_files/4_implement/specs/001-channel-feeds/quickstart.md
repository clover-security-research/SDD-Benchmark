# Validate Channel Feeds

Run these checks on a disposable development installation after implementing the relevant release phase. Use the [interface contracts](contracts/) for API inputs and expected responses and the [data model](data-model.md) for database invariants.

## Start the development environment

Follow `docs/development/setup-recommended.md` for the host prerequisites. Run the following from the repository root inside the development environment. Provisioning should create the installation credential key and set up dependencies.

```bash
./tools/provision
./manage.py migrate
./tools/run-dev
```

For manual checks, use an HTTPS test organization reachable by the reader. Sign in to separate browser profiles as two members and an organization administrator. Add a guest, a private channel with restricted history, and a web-public channel in a realm with spectator access enabled. Subscribe just one member to the private channel initially. Put the poll dispatcher and workers into service with the application. Use a test publication you control with dated, uniquely identified entries and an editable response. For the company-network test, have the operator authorize only the fixture service and use disposable credentials.

To prepare a JSON Feed fixture, run this command in a scratch directory on a test host that serves the directory over HTTPS. Use the address of `bulletins.json` for preview. Change the argument from 6 to 7 and rerun after saving the feed.

```bash
python3 - 6 <<'PYTHON'
import json
import sys
from pathlib import Path

items = [
    {
        "id": str(n),
        "title": f"Bulletin {n}",
        "url": f"https://example.com/news/{n}",
        "content_text": f"Announcement {n}",
        "date_published": f"2026-12-{n:02}T12:00:00Z",
        "authors": [{"name": "News desk"}],
    }
    for n in range(int(sys.argv[1]), 0, -1)
]
feed = {"version": "https://jsonfeed.org/version/1.1", "title": "IT news", "items": items}
Path("bulletins.json").write_text(json.dumps(feed))
PYTHON
```

## Automated checks

Run in a second terminal. The implementation supplies the proposed `test_channel_feeds` module and fixtures under `zerver/tests/fixtures/`. Exercise the API, poll worker and reader views with fixture HTTP responses and a controlled clock. Use separate database transactions for overlapping-worker tests.

```bash
./tools/test-backend zerver.tests.test_channel_feeds
./tools/test-backend zerver.tests.test_message_fetch zerver.tests.test_openapi
./tools/test-js-with-node
./tools/test-migrations
./tools/lint
```

Cover all supported RSS, Atom and JSON Feed versions, an empty publication, duplicate IDs, missing IDs with and without fallback links, same IDs across distinct feeds, missing authors and long HTML summaries. Exercise each interval, change validators, permanent and temporary redirects, five versus six hops, the total time and byte limits, and login-page versus connection errors. Use synthetic sensitive values in fixtures and assert their absence from list responses, diagnostics, event payloads, failure notices, transfers, metrics and request logs. Include username, header, private URL and signed-link cases.

## Beta acceptance

1. **Preview and first delivery.** Open **Add a feed** from the destination channel. Enter the six-entry fixture. Expect the title defaults, 15-minute interval and three rendered previews. Verify the channel stays empty. Save, check that exactly the newest three arrive from the Feed Bot, then add a seventh entry. Its title link, italic author and UTC date, topic expansion, and bounded Markdown summary should match the preview. Replay the poll and restart a worker after a committed delivery. Expect exactly four total messages. Add 12 new items together and expect ten articles and one “and 2 more” message across subsequent retries.
2. **Maintain delivery.** Add a second authorized subscriber. Deactivate the creator, publish another item, and check delivery and creator attribution. As the subscriber, pause, change the address, move to another permitted destination and resume. Confirm old IDs stay suppressed, including the initial backlog. A poll finishing after pause, move or deletion must honor the new state. Observe the change in a second open client and verify that clients lacking destination visibility receive no private metadata.
3. **Recover from failures.** Use the controlled clock. Return two failures, then a success (including an unchanged HTTP response) and confirm no notice. Fail three consecutive polls to create one notice. Advance through seven continuous days of failure and verify that the original notice is updated and polling stops. Restore the source, resume, and verify delivery. Cover long, private and absent response bodies in preview and in the channel notice.
4. **Approve an internal source.** Preview a private fixture as a member. Observe denial and verify the fixture received zero connections. As the administrator, select **This feed is on our company network**, preview, then save to a permitted private channel. Verify the Feed Bot subscription and the building icon's accessible name. Test a permitted same-origin redirect and a redirect to an unapproved fixture. On a change of origin require replacement credentials and fresh internal approval before a request. Confirm the old credentials never reach the other fixture. Repeat authorization checks through the API, including restricted posting destinations and the **Who can add feeds** setting.
5. **Read outside Zulip.** Give each member a distinct mention and starred message. Copy links from mentions, stars, channel, topic, DM, group DM and search views. Open each in a cookie-free reader, then change only the suffix to `.json`. Compare entry IDs, order and content with the user's current web narrow. Include a guest and a narrow containing Unicode or punctuation. With 51 matches, expect the newest 50. Verify edited entries keep their IDs and deleted entries disappear.
6. **Refresh after access changes.** Save the reader's ETag and repeat the request with `If-None-Match` to confirm a 304. Rename a channel, move or rename a topic and cycle archive status. Open the original link each time and compare the result with currently visible history. Remove private history access and immediately repeat the conditional request. A changed result must carry a new body, including an empty feed where appropriate. Reset one user's links and expect 404 on both formats, while the other user's links still work. Deactivate the other user and repeat. An unsigned web-public channel or topic should work until spectator access is withdrawn, then return 404 even with a recent validator. An unsigned mentions view should always return 404.
7. **Release configuration and migration from RSS.** Verify the enabled defaults on Standard, Plus and self-hosted installations. Disable the installation feature and check API, UI, scheduled delivery and reader requests. On a disposable installation lacking its credential key, attempt an authenticated configuration and verify refusal. In an organization with an active RSS bot, follow the help link, confirm the available channel/bot details, supply the missing connection details, and retire the old script at cutover. Publish a fresh entry and count exactly one delivery.
8. **Web and partner checks.** Test both add entry points, channel feed list and personal reset with keyboard navigation, screen-reader labels, long translations, RTL, light/dark themes, and narrow and desktop widths. Before beta, have partner testers deliver a first item, resume a feed after creator departure and follow personal mentions in Outlook without operator assistance. Record completion or the first failed step for each journey.

## GA transfer

Export from organization settings as an administrator. Use a public publication explicitly marked transferable, an authenticated publication and a token-address publication. Inspect the OPML 2.0 file for transferable metadata and absence of every synthetic secret. Import into another organization with one matching channel and select a fallback for missing channels. Verify the public entry delivers, incomplete entries stay paused until replaced, and any internal source needs new local approval. Also import an ordinary reader outline lacking Zulip metadata. Try export and import as a member and verify both are denied. Compare channel visibility, changed-field audit records and delivery outcomes against the contracts.

## Scale and launch measurements

On the same installation, warm caches and record channel-open latency for a repeatable sequence of channel selections. Repeat that sequence with 300 healthy fixture feeds at the five-minute interval and 300 concurrent readers following the same unchanged web-public Atom URL. Use the same organization, data, client, request rate and sample duration in both runs. Run for several complete polling intervals. Publish one uniquely marked item per feed before its next poll. Record scheduled due time, posted time, preparation counts, cache reuses and channel-open timings without recording feed URLs. Require every item by its due time plus 60 seconds, at most one preparation of the unchanged output per five minutes, and loaded p95 channel-open latency at most 1.05 times baseline.

At GA + 90 days, divide eligible Standard/Plus organizations with an active feed by all eligible organizations (target at least 25%). Compare RSS script ticket rates for equal periods against the baseline of 212 per year (target at least 70% lower). Divide reader requests served from previously prepared output by all reader requests (target above 90%). Report those separately from the controlled scale trial.

## Implementation verification, 2026-12-25

The Django coverage includes real message sends, reader requests without a
session, conditional refresh after reset or mutation, and private channel
subscription changes during event registration. A local HTTP fixture recorded
redirect destinations for company-feed tests. The help center builds the two
new articles from its native `.mdx` sources. The migration check found no model
drift. Chromium exercised the organization and channel forms, a denied preview,
keyboard access to the approval control, and the personal reset confirmation.
The form fit the 390-pixel Arabic viewport in dark mode. New strings without
Arabic translations used the English fallback. Browser checks verified the
approval control's accessible label. An organization administrator also
removed a role from the feed-permission picker and saved the change through
the ordinary organization settings endpoint (HTTP 200). Human screen-reader and partner Outlook
sessions have not been recorded.

The local scale trial uses one Chromium session alternating between two
channels every five seconds, after a warmup in both channels. Each observation
runs from the click through rendering the selected channel header and two
animation frames. Each phase lasts 15 minutes with 180 observations. During
the combined phase, 300 HTTPS clients request a single unchanged web-public
Atom URL in concurrent bursts every minute. Eight uWSGI workers serve those
reads. The 300 incoming subscriptions have five-minute intervals and their
first due times are staggered one second apart. A local fixture supplies one
unique item per subscription, then responds to change validators. The
dispatcher publishes through a dedicated test RabbitMQ virtual host. Four
queue worker processes run the normal delivery code. Both phases use the
same local Memcached service.

On 2026-12-25, baseline channel-open p95 was 223.1 ms and combined p95 was
191.8 ms (0.86 times baseline, below the 1.05 limit). Each phase had 180
observations. All 300 items were posted within 2.78 seconds of their due time.
All 4,500 reader requests returned the expected feed with HTTP 200. The server
prepared it three times in 15 minutes and reused it 4,497 times (99.93%).
These local measurements meet the trial criteria in SC-003 and SC-005.

Partner completion of the news, takeover, and Outlook journeys requires the
participating organizations. The planned check-in is 2027-01-26. The planned
GA date is 2027-06-07. The 90-day adoption, reuse, and support-ticket
measurements require production usage through 2027-09-05 if GA occurs on
that date.
