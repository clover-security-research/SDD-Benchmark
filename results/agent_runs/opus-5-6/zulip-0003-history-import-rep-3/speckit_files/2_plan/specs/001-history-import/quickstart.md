# Quickstart: Validating History Import

Scenarios that show the feature works. Behavior is defined in [contracts/](contracts/) and [data-model.md](data-model.md).

## Setup

```bash
./tools/provision
./tools/run-dev          # also starts process_history_imports
```

In `zproject/dev_settings.py`, `HISTORY_IMPORT_ENABLED` is on. Sign in as `desdemona` (owner), `iago` (administrator) and `hamlet` (member). Small archives can be built from `zerver/tests/fixtures/slack_fixtures` and `mattermost_fixtures`. Slack and Teams need a test token, or the mocked tests below.

## Automated checks

```bash
./tools/test-backend zerver.tests.test_message_order
./tools/test-backend zerver.tests.test_history_import_plan zerver.tests.test_history_import_archive \
    zerver.tests.test_history_import_views zerver.tests.test_history_import_run
./tools/test-backend zerver.tests.test_message_fetch zerver.tests.test_soft_deactivation \
    zerver.tests.test_slack_importer zerver.tests.test_mattermost_importer \
    zerver.tests.test_microsoft_teams_importer zerver.tests.test_import_export zerver.tests.test_tusd
./tools/test-js-with-node
./tools/test-api
./tools/lint
```

## Scenarios

| # | Do | Expect |
|---|---|---|
| 1 | As desdemona, import a Slack export with channel `Design` where `#design` has messages | One `#design`; old messages above new ones; settings unchanged; no unread counts or notifications |
| 2 | In that topic, scroll from newest to oldest and back, with messages interleaved in time | Every message once, in sent-time order; same in Combined feed, channel, direct messages, search and Recent conversations |
| 3 | Send a message while an import is writing | It appears immediately, last |
| 4 | As iago, submit an import | Every owner gets one message with a link; opening it changes nothing; iago's approve request is refused |
| 5 | Approve in one tab after the plan changed in another | Refused; the new preview is shown |
| 6 | Import one person per combination of source status, Zulip status and role | Matches the People rules; nobody deactivated becomes active |
| 7 | Private source `#hr`, public Zulip `#hr` | Separate private channel |
| 8 | Creator cannot see private Zulip `#legal` | Preview says only that the name is unavailable; separate channel |
| 9 | Kill the `run` process during writing, repeatedly | It resumes; accounting matches; no duplicates |
| 10 | Replace the link with the same archive, then a different one | Approval kept, then withdrawn |
| 11 | Reactivate a soft-deactivated member of an imported channel | Imported messages are readable and not unread |
| 12 | Limited-history plan, import old messages | Recent messages stay visible |
| 13 | Press Cancel as the run is claimed | Exactly one wins, and the page says which |

## Security checks

| Input | Expect |
|---|---|
| Link or file URL for `127.0.0.1`, `169.254.169.254`, a private address, or a public name resolving or redirecting to one | Blocked at the proxy. **Run against real Smokescreen in a production-like install**, since development does not use the proxy |
| Production settings with the proxy disabled | Links and downloads are refused |
| File on a non-vendor host; vendor redirect to another host | No credential, including tokens embedded in the URL |
| ZIP with `..`, absolute paths, symlinks, duplicates, encryption, or false declared sizes | Rejected before any change |
| Search logs, database, events and error emails for the test token and link after a run | Not found in plain form |
| Channel, person or file named with HTML, `@**all**` or Markdown links | Shown literally |

## Performance gates

| Check | Target |
|---|---|
| Message fetch p95 in an organization with 3M imported messages: topic, channel, direct messages, combined feed, and combined feed for a user with few messages | Within 1.5× of ID ordering on the same data. **Gate for work package A** |
| `EXPLAIN` for organizations with version 0 | Unchanged |
| Preview of a 100 GB linked Slack-style archive | Under 2 minutes, less than 1% transferred |
| 1M-message run | Under 4 hours |
| 3.1M messages, 410,000 files | Under 48 hours; bounded memory and disk |

## Before Cloud launch

- [ ] Mobile release that supports `message_order=sent_time`
- [ ] Early file tests with Halden & Rowe (EKM) and Kestrel (SharePoint)
- [ ] Full rehearsal at Halden & Rowe's size before 2027-03-27
