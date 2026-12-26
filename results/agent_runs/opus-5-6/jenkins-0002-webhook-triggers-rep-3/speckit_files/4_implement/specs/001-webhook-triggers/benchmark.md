# Load Check: Inbound Webhook Triggers

The load check of [quickstart.md](./quickstart.md), for SC-002 and SC-011. Measured on 2026-12-26.

## Result

- **SC-002** (99% acknowledged within 200 ms at 50 deliveries per second): **met by the software, not shown on a normal disk.** With job data in memory, p99 was 34 ms. On the available disk it was 1374 ms, because that disk was overloaded by other users of the machine. **Repeat this check on a quiet machine with a local SSD before the release.**
- **SC-011** (no measurable increase of the time to schedule a build): **no increase found.** The differences are smaller than those between two idle phases, so a small effect cannot be ruled out.
- Every delivery of both runs was answered with `202`. There was no `503`, and no delivery was waiting at the end.

## Setup

- 50 correctly signed deliveries per second for 10 minutes (30,000), each with a new ID and a body of 8 KB. One in 50 passes the ref pattern and starts a build
- **Build Now** requested every 0.5 seconds for another job, before, during and after the load
- Jenkins with 8 processors and a heap of 2 GB, sender on the same machine, default webhook settings
- Shared machine with 192 processors and a load average of 400 to 790 from other users. Writing 4 KB to its disk with `fsync` took 16 ms (p50) and 140 ms (p99) without Jenkins

## Measurements

Times in milliseconds, measured by the sender.

| Run | Acknowledgement p50 | p95 | p99 | max |
|---|---|---|---|---|
| 10 minutes, job data in memory (`tmpfs`) | 3 | 11 | 34 | 1210 |
| 10 minutes, shared disk | 89 | 718 | 1374 | 3652 |
| 1 minute, shared disk while it was less busy | 13 | 123 | 194 | 365 |

| Run | Build Now, idle before: p50 / p95 | Under load: p50 / p95 | Idle after: p50 / p95 |
|---|---|---|---|
| 10 minutes, job data in memory | 97 / 289 | 29 / 296 | 12 / 34 |
| 10 minutes, shared disk | 31 / 218 | 63 / 328 | 233 / 837 |
| 1 minute, shared disk while it was less busy | 12 / 24 | 12 / 161 | 17 / 133 |

## What limits the rate

Nearly all time is spent waiting for the disk. A delivery is acknowledged after two files have been forced to disk (FR-016), so the acknowledgement takes at least twice as long as one `fsync`. A disk with a p99 of more than about 100 ms cannot meet SC-002.

The first run found that processing wrote each filtered delivery four times. Processing then handled only about 31 deliveries per second on this disk, and 2,624 were waiting after 10 minutes. Description and outcome are now written together, and content only if something was taken from it. After that, no deliveries were left waiting in any run.
