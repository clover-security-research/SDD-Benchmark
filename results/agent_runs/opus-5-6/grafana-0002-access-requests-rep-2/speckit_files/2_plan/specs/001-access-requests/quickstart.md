# Quickstart: Validating Access Requests

Proves the feature end to end. Shapes are in [contracts/](contracts/), tables in [data-model.md](data-model.md).

## Setup

`conf/custom.ini`:

```ini
[feature_toggles]
accessRequests = true

[access_requests]
enabled = true
sweep_interval = 5s
oncall_allowed_destinations = localhost:9099

[smtp]
enabled = true
host = localhost:1025
```

```bash
make devenv sources=maildev
make run        # terminal 1
pnpm start      # terminal 2
```

As `admin`, create users `ines` (Viewer), `jonas` (Viewer) and `kemal` (Viewer), and a folder *Payments* with a dashboard. Remove the Viewer and Editor roles from the folder's permissions and give `jonas` Admin on it.

## Automated checks

```bash
go test ./pkg/services/accessrequests/...
go test -run 'TestIntegrationAccessRequests' ./pkg/services/accessrequests/...
go test ./pkg/services/org/orgimpl/ ./pkg/services/accesscontrol/resourcepermissions/ ./pkg/middleware/
go test -run TestOSSMigrationIDsGolden ./pkg/services/sqlstore/migrations/
pnpm exec jest --no-watch public/app/features/access-requests
pnpm typecheck && pnpm lint && make lint-go
pnpm e2e:playwright e2e-playwright/various-suite/access-requests.spec.ts
```

Run the integration tests on PostgreSQL and MySQL too: `make devenv sources=postgres_tests,mysql_tests`, then `make test-go-integration-postgres` and `make test-go-integration-mysql`.

## Manual scenarios

| # | Do | Expect |
|---|---|---|
| 1 | As `ines`, open the dashboard link | Request page. In the network tab, no URL, description, email or dashboard list |
| 2 | Submit View for 2 minutes (set by API: `durationSeconds: 120`); approve as `jonas` | Email in maildev; the open page moves to the dashboard within seconds |
| 3 | Wait 2 minutes | Dashboard blocked again; request shows *Expired* |
| 4 | Open a link to a UID that does not exist | Today's not-found page |
| 5 | As `jonas`, request access to something in *Payments* that only he administers | Pending; he cannot decide; org admins are asked |
| 6 | Set two approvals. Approve twice as one person, then as a second | Applied only after the second person |
| 7 | Enable elevation as `admin` with explicit approvers and a custom on-call source on `localhost:9099` returning Kemal's address; verify his email. As `kemal`, request Editor from the ⋯ menu | Approved at once by "On-call schedule" |
| 8 | Repeat with the source stopped, slow, returning HTML, or listing someone else | Goes to approvers within 10 s; never automatic |
| 9 | As `jonas`, change the on-call source | Elevation suspended until `admin` confirms |
| 10 | Stop Grafana before a grant ends; start it afterwards | Reverted at startup |
| 11 | Turn `accessRequests` off during a grant | No new requests; the grant still ends |
| 12 | Create an overlapping Editor and Admin elevation (needs `accessRequests.orgAdminElevation`), end them in either order | Highest remaining role each time, then the original |
| 13 | During an Admin elevation, create a service account and token, and give yourself folder Admin | All disabled or removed at the end; access given to others is listed |

**Slack**: `go test -run TestSlackCallback ./pkg/services/accessrequests/slack/` covers valid, missing, wrong, stale, replayed, altered, wrong-channel, requester, ineligible and ambiguous clicks. For a live check, expose Grafana through a tunnel, set the app's interactivity URL and verify the contact point from the policy tab.

**Two servers**: point two instances at one PostgreSQL database. Approve on one and open the dashboard through the other within about a second. Each email arrives once and each grant is reverted once.
