# Pull request text: Service Desk

## Title

`feat: add Service Desk`

## Description

```markdown
Add Service Desk, off by default. People without an account send requests to a repository by email or a web form. Agents answer them in Gitea, add internal notes and escalate to repositories they can't see. Customers follow their requests in a portal. Support teams no longer need a separate helpdesk next to Gitea.

Requests are issues that only agents can see. "Service Desk" is a new team unit, and webhooks receive requests only if they opt in.

The queue stays fast with 50,000 requests: its slowest filter took 0.1 s and a search 0.6 s, on SQLite and PostgreSQL.

Release note: the issue index is rebuilt once after the upgrade. Issue search is incomplete until it is done.

Assisted-by: Claude Code:claude-opus-5-6
```

Add the screenshots after the text: before and after for the repository header, team form and webhook settings, and one of each new page.

## Notes for reviewers

- Two queries still include requests on purpose: `RemoveIssueWatchersByRepoID` in `models/issues/issue_watch.go`, because access was lost to them too, and the issues-by-label metric in `models/activities/statistic.go`, which has only totals.
- `gitea_downloader.go` lists issues without the SDK until the SDK knows `desk_request`.
- `Test_MigrateFromGiteaToGitea` has a renamed response file, because the page size depends on the number of issue columns.

## Timing

50,000 requests on one desk, median of five page loads:

| Page | SQLite | PostgreSQL 14 |
|------|--------|---------------|
| Open | 17 ms | 89 ms |
| Closed | 19 ms | 79 ms |
| Unassigned | 41 ms | 116 ms |
| Mine | 44 ms | 111 ms |
| Waiting on customer | 47 ms | 75 ms |
| Escalated | 94 ms | 106 ms |
| One label | 42 ms | 93 ms |
| One reporter | 29 ms | 47 ms |
| Search | 446 ms | 610 ms |
| Metrics | 185 ms | 95 ms |

From delivery to acknowledgement: 2 seconds with a local mail server (SC-001). The server needs less than 0.1 seconds for a form submission and for an escalation (SC-002, SC-003).

## Change for the documentation repository

Add `docs/service-desk-setup.md` as "Setting up Service Desk" to the administration section, and this to the configuration cheat sheet:

```markdown
## Service Desk (`service_desk`)

- `ENABLED`: **false**: Enable Service Desk for this instance.
- `PORTAL_LINK_VALIDITY`: **168h**: How long an unused portal sign-in link stays valid.
- `MAX_REMOTE_IMAGES`: **20**: Maximum number of remote images downloaded per message. Set to 0 to download none.
- `MAX_REMOTE_IMAGE_SIZE`: **5242880**: Maximum size of one remote image, in bytes.
- `TRUSTED_AUTHSERV_ID`: **_empty_**: Name your mail server writes in its `Authentication-Results` header. Set this only if the server always adds this header at the top and removes forged ones. If empty, every emailed sender is unverified.
```
