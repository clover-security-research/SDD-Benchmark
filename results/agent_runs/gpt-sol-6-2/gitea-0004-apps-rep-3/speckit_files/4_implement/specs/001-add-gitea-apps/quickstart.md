# Validate Gitea Apps

Run these scenarios against a build that implements the plan. Use a disposable SQLite Gitea instance, Git and Git LFS, a supported test package client and a webhook receiver reachable under the instance policy. Use a local OAuth callback and manifest conversion receiver. Follow the repository build prerequisites in `docs/build-setup.md`.

```sh
make help
make build
GITEA_WORK_DIR="$(mktemp -d)" ./gitea web
```

Complete the installer with SQLite. Create a site admin, an organization owner, a repository admin who is not an organization owner and a collaborator. Create two organization repositories, a protected branch, a package linked to the covered repository and an unassociated package. Give the collaborator write permission on one repository and read on the other. Enable packages and LFS in the test instance.

| Scenario | Actions and expected result |
| --- | --- |
| Register and install | Create ReleaseDesk, generate two keys and try a third. Verify one-time PEM, clear limit error, no bot sign-in, public directory visibility and selected install callback. Request an app as repository admin and confirm notification without installation. Change visibility to private and confirm existing external installations remain usable while new ones are denied. |
| Transport scope | Mint an installation token following the credential contract. Publish a release, clone and push over Git HTTP, upload and download an LFS object and read/write an associated package using matching grants. Repeat against an uncovered repository, with read-only grants for writes, and with an unassociated package. Verify rejection and absence of changes. Try requesting a broader token and invoking an unmapped route. |
| Coverage and lifecycle | Rename a selected repository and reuse its token. Remove and re-add it, then transfer it out and back. Verify that only fresh eligible tokens regain access. Add a repository to an all-repositories account and compare old and new tokens. Delete a signing key, suspend one installation and then suspend the entire app. Check immediate denial and fresh issuance after resumption. Uninstall and verify previously issued tokens stay denied. |
| Updates and events | Queue matching events on covered and uncovered repositories. Hold an attempt until after coverage removal and check suppression. Verify installation IDs, body signatures, lifecycle notices, delivery history and eligible redelivery. Change permissions and events and verify in-app/email notice and Updated labels. Approve one installation, test removal behavior on old and new tokens, and verify a stale approval cannot apply a newer revision. |
| Delegation and checks | Install on both repositories, authorize the collaborator, and test read filtering and write denial on the read-only repository. Verify user and app attribution on each supported resource. Revoke consent and test the previous access and refresh credentials. Post a status and check run as an app, require the check and verify app identity matching. Add the bot to push, merge and bypass lists, then verify those lists cannot extend grants. |
| Manifest | Review a valid manifest and confirm once. Redeem the returned code and repeat, then try an expired code using the test clock in integration coverage. Verify the stored 256 × 256 logo still loads with the source offline. Try a disallowed redirect and an invalid image. Verify safe diagnostics, limits and review before creation. |
| Instance controls and upgrades | Disable Apps and verify access and delivery stop while an independent OAuth client works. Check personal registration control, owner limits, secret-free audit entries and operator metrics. Upgrade a fixture with existing users, OAuth clients and protected branches and verify existing flows. |

Use [the endpoint and credential contracts](contracts/interfaces.md) for request shapes and [the data model](data-model.md) for state transitions. For implementation acceptance, exercise the focused feature tests and the established repository suites.

```sh
make test-backend
make test-integration
make test-e2e
make generate-swagger
make swagger-validate
make fmt
make lint-go lint-templates
```

Run integration and migration coverage on the repository's configured SQLite, PostgreSQL, MySQL and MSSQL jobs. Use deterministic queue and clock controls for expiry and dispatch tests. During partner validation, time manifest handoff and install review against the five-minute and 90% targets, and compare the June 2027 machine-user inventory against the owner-confirmed baseline.
