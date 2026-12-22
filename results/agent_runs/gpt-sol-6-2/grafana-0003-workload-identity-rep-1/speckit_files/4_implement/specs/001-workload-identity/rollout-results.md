# Workload identity rollout measurements

Preview measurement status as of December 8, 2026. A disposable fixture exercised the setup workflow. The preview-user median and production adoption and revocation baselines require a preview cohort and rollout telemetry.

| Measurement | Target | Status |
|---|---|---|
| Median time to first authorized request | Under 10 minutes | Pending a timed preview cohort |
| Active Grafana Terraform provider stacks using workload identity | 30% by the end of Q3 2027 | Pending Cloud rollout instrumentation |
| Static service account token revocations triggered by secret scanning | 50% lower year over year | Pending the rollout baseline and comparable reporting period |

Start each usability timer when a preview user begins configuring a service account. Stop it on the first successful workload-authenticated Grafana request. Record unsuccessful attempts separately and report the cohort size with the median. Use distinct Cloud stacks with an active Grafana Terraform provider as the adoption denominator. Compare equivalent year-over-year revocation windows using secret-scanning revocations of static service account tokens.
