# Private Plugin Hub release validation

The feature remains default-off. Local tests cover account and stack authorization, signed private review, registered destination checks, account and offline public trust, protected template previews, operation queues, and lease fencing. React tests cover review authority, catalog selection, async install status, template redaction, pinning, rollout outcomes, and the disabled view.

| Criterion | Evidence required | Status |
|---|---|---|
| SC-001 | Percentage of Enterprise accounts with a private publication within 90 days of GA | Pending GA and cohort data |
| SC-002 | Median completion time and incomplete rollout rate across opted-in targets | Pending eligible-product fleet measurements |
| SC-003 | Unsigned-loading rate at adoption and 90 days later for the same cohort | Pending cohort data |
| SC-004 | p90 time behind the latest eligible approved version on reachable unpinned stacks | Pending eligible-product update measurements |
| SC-005 | First-attempt provisioning success rate from representative preview administrators | Pending partner preview |
| SC-006 | Eligible-product acceptance results for rejected artifacts, account isolation and secret redaction | Local cases pass. Eligible-product acceptance remains pending. |

The Playwright project discovers the Hub scenarios in `e2e-playwright/plugin-catalog-suite/tests/plugin-hub.spec.ts`. Their execution requires a provisioned eligible fixture, `GRAFANA_URL`, `PLUGIN_HUB_E2E_FIXTURE`, and separate author, curator, installer, administrator, and foreign-account fixture tokens. Offline counters must be gathered at the eligible deployment boundary.

Pre-GA security review and Enterprise GA and Grafana Cloud enablement decisions are pending. Cross-stack activation and offline outcomes require a configured product runtime, destination policy, secret resolver, and worker routing implementation. No release dates or measured outcomes have been recorded.


## Implementation status

The task list tracks two remaining product integrations. The stack worker and installer expose verified activation, compensation, and reload hooks. Eligible builds still need to provide the concrete stack-local runtime adapter that uses those hooks. Protected references go through the account template protection contract. Eligible builds still need to bind that contract to their envelope-encrypting secrets service.

Local verification used the Hub service, migration, feature-toggle, manager, signature, HTTP API and server builds and tests. All six React tests passed. Playwright discovered six Hub scenarios. The eligible-product scenarios and release measurements require the external fixture and product evidence described above.
