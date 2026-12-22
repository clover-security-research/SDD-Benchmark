# Quickstart | Validate Alert Response Actions

Run these checks after implementation. Use the repository-pinned Go and Node toolchains, pnpm and GCC. For manual validation use a disposable Grafana instance, a controlled HTTP echo endpoint, test Slack and Teams destinations, and an SMTP capture service. Use a Viewer with folder access, a Viewer outside the folder, an Editor and three eligible approvers. For end-to-end link tests, set Grafana's external URL to a browser-reachable address.

From the repository root, install dependencies and start the services in separate shells.

```sh
pnpm install --frozen-lockfile
GF_FEATURE_TOGGLES_ENABLE=alertingResponseActions make run
pnpm start
```

Enable the controlled destination in operator policy if needed. Use embedded SQLite for one process and a shared PostgreSQL or MySQL database for three Grafana replicas, with identical settings for all replicas. Configure notification delivery and a single Grafana-managed test rule where the same instance labels can go Firing → Normal → Firing.

| Check | Steps and expected result |
|---|---|
| Author and test | Create an HTTP action using templated labels in URL, headers and body. Add a secure header and configure the receiver to echo it in a body over 4 KiB. Test using a sample and a real accessible instance. Verify scoped history, response status, redaction, byte bound and curl placeholder. Submit missing required input, an invalid template and a redirect outside policy and confirm actionable errors with zero prohibited requests. |
| HA and retries | Attach Automatic with resolve enabled. Fire twice through Normal across three replicas. Verify two firing runs and one independent resolve run if ending the scenario in Firing. Fire a second instance and confirm its run is independent. Switch the receiver to 503 and verify three attempts in a single automatic run. Restart a worker after a claim in a fault-injection test and verify ambiguous dispatch is not replayed. |
| Link operations | Deliver Slack bot and webhook messages, Teams cards, HTML email and a JSON webhook. Open every idle link as a preview and verify zero mutations. Confirm ACK and default 4h silence signed out. Confirm a template-generated 8h regional silence. Verify timeline attribution and Slack thread feedback when available. Alter a link, disable links, re-enable them and delete/recreate a rule using the same UID. Verify old handles can be rejected without changing state. |
| Approval | Exercise quorums 1–3 across manual, link, automatic and test triggers. Verify no attempt until quorum, requester denial, duplicate acknowledgement after completion and immediate execution eligibility at quorum. Race approval against rejection and use a controlled clock for expiry at two hours. Rejected and expired runs send zero requests. |
| History and permissions | As the allowed Viewer, compare detail from timeline, rule Runs and global Runs and filter by rule, action and state. As the excluded Viewer, verify collection and direct detail access both hide the run. Test scoped internal Grafana operations after disabling the original action author. |
| Provisioning and operations | Round-trip attachments through both rule surfaces and file provisioning, including omitted and empty lists. Apply and refresh using the release-compatible Terraform provider and confirm no cleartext secure fields in Grafana responses. Use a low attempt cap and short retention in tests. Verify cross-replica throttling, history cleanup, one terminal summary, Prometheus values and usage reporting. |
| Responder and author studies | Record first-attempt completion and time for unauthenticated 4h silence and for locating a failed run and identifying the wrong input. Evaluate against SC-002 and SC-005 in the spec. |

Run focused suites after the planned packages and component tests exist.

```sh
go test ./pkg/services/ngalert/responseactions/... ./pkg/services/ngalert/store/... ./pkg/services/ngalert/schedule/...
go test ./pkg/tests/api/alerting/... ./pkg/tests/apis/alerting/...
pnpm exec jest --no-watch public/app/features/alerting/unified/components/response-actions public/app/features/alerting/unified/rule-editor
```

Use the repository SQL integration matrix for concurrency and migration coverage. Keep automatic HA checks deterministic with `testing/synctest`, controlled clocks and synchronization barriers where appropriate.

## Implementation validation

The disabled-flag API check returned 404 for the library. SQLite and PostgreSQL passed the response action store checks. MySQL passed the concurrent episode and approval claim checks. The full MySQL suite exceeded its timeout while preparing isolated test databases.

| Success criterion | Observed result |
| --- | --- |
| SC-001 | Three concurrent SQL observers produced one run for the first firing episode, one for the next firing episode, and a separate resolve run. A three-process Grafana delivery test remains pending. |
| SC-002 | The SQLite API test confirmed a four-hour silence while signed out and returned the same receipt on repetition. No representative responders were available for the timed study. |
| SC-003 | SQL tests cover quorums one through three for automatic, manual, test, and link triggers. They also cover self-approval denial, duplicate acknowledgements, rejection, expiry, and exclusive claims. |
| SC-004 | A test run sent to a controlled HTTP receiver was visible to a Viewer with folder access. The API and UI tests exercise shared run URLs, filtered history, redaction, cross-org denial, and recorded folder visibility after rule deletion. |
| SC-005 | The run details and curl UI have automated coverage. No representative action authors were available for the timed study. |
| SC-006 | Grouped email controls and inert confirmation previews have automated coverage. Default Slack, Teams, and webhook controls and Slack thread feedback remain pending. |

The pinned `github.com/grafana/alerting` module supports the email sender integration. The remaining channel controls need notification module support. The checked provider release was Grafana Terraform provider v4.57.0. Its rule group schema lacks response action attachments, so response action apply and refresh remain pending. [Provider v4.57.0 rule group schema](https://raw.githubusercontent.com/grafana/terraform-provider-grafana/v4.57.0/docs/resources/rule_group.md)
