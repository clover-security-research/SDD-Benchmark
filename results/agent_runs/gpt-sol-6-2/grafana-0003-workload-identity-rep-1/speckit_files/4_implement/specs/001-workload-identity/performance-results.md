# Workload identity performance results

The local comparison used one Grafana server with SQLite WAL, the same organization and Admin service account, and `GET /api/dashboards/uid/workload-smoke` for both credentials. The Linux x86-64 host exposed 16 logical CPUs. A loopback client offered 2,000 requests per second for 10 seconds with 128 HTTP workers and a 256-request queue. It counted queue drops separately from completed HTTP errors.

| Credential | Offered | HTTP 200 | HTTP errors | Queue drops | Successful requests per second |
|---|---:|---:|---:|---:|---:|
| Static service account token | 20,000 | 1,839 | 0 | 18,161 | 151.6 |
| Workload credential | 20,000 | 2,697 | 0 | 17,303 | 229.0 |

The final run used the rebuilt backend after compilation finished. Both credentials fell short of 2,000 successful requests per second. The run compares the two credentials on the same workload and does not establish capacity at the preview target.

The auth client test constructs the account and permission snapshot without user or permission sync. The replica rotation test verifies both the retiring and prepublished ES256 keys with the database dependency absent. The additional database lookup count for local credential authentication is zero. Dashboard storage and authorization are separate from that verification path.

A two-service integration test sharing one database enforces a common issuer-subject budget, including a verified audience failure. A controlled-clock rotation test accepts credentials from both keys across the handoff and rejects them at hard expiry. Shared issuer lease tests enforce one unknown-key refresh across instances per 30-second interval.
