# Quickstart: Validating Shared Build Links

Addresses, bodies and status codes are in [contracts/](contracts/). States are in [data-model.md](data-model.md).

## Prerequisites

- The JDK and Maven versions in `CONTRIBUTING.md`, and `curl`. Frontend commands need the Node and Yarn setup described there.
- For manual checks: a development controller with security on, users `sharer` (Job/Read), `owner` (Job/Configure) and `admin`, and **no** permissions for `anonymous`. Set the root URL.

## Build and automated tests

```sh
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl core test -Dtest='jenkins.share.*Test'
mvn -pl test test -Dtest='jenkins.share.*Test,ResourceDomainTest'
yarn lint && yarn test
```

Before merging, run the full `core` and `test` suites: the feature is on by default in test controllers (R10).

Run a controller with `mvn -pl war hpi:run`, then open the address it prints. In an existing home, enable the feature in **Manage Jenkins → Shared Build Links**.

## Manual scenarios

In the commands, `$B` is a build URL, `$AUTH` is `user:apitoken`, and `$L` is a link's address.

```sh
curl -s -u "$AUTH" -H 'Content-Type: application/json' \
  -d '{"label":"Demo","sections":["console"],"days":1}' "$B/share/create"
```

| # | Do | Expect |
|---|---|---|
| 1 | Create a Console link and open it in a private window | Summary and Console; no login, sidebar, breadcrumb or search |
| 2 | `curl -i "$L"tests`, `artifacts`, `related`, `rerun/status` | Identical 404 responses |
| 3 | Open the link while signed in as `admin` | The same page as in the private window |
| 4 | Revoke it, then request `$L`, `$L`console and `$L`api/json | 410 each time |
| 5 | Turn sharing off for the parent folder, then on again | 410, then 200 |
| 6 | Share a large artifact with limit 1: `curl --limit-rate 1M -O "$L"artifacts/big.bin`, interrupt, resume with `-C -` | Completes; a second download gets 403 with the limit message; Summary still works |
| 7 | With one use left, start 20 downloads in parallel | One succeeds |
| 8 | Share an upstream build with Related builds; try a visible, an unrelated, a hidden and a nonexistent build under `related/` | 200, then three identical 404 responses |
| 9 | Share a parameterized build with Re-run; submit an allowed choice, then an unknown one, then an extra parameter | Queued with the shared-link cause; 400; 400 |
| 10 | `GET` and `HEAD` every address of that link | Nothing is queued |
| 11 | Test a webhook to `https://localhost/` and to an approved host that redirects there | "Not approved" both times; no request reaches `localhost` |
| 12 | Create links with `create-share-link` as a user without Job/Build and `--sections rerun` | Refused |
| 13 | Restart Jenkins | Links, remaining downloads, revocations and pending deliveries are unchanged |
| 14 | Search logs, a thread dump and `share-links/` for the id from `$L` | Not found (the container's access log, if enabled, is outside Jenkins' control) |
| 15 | Configure a resource root URL, create a link, and open another Jenkins address on that host | The link works; the other address returns 404 |

## Load check (SC-006)

Create 40 links to one finished build with a typical log. Request each link's page and JSON every 30 seconds for 15 minutes while builds run. Expect 95% of responses within 1 second, prepared content below 64 MB, and no measurable change in build throughput compared with the same run without polling.
