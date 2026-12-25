# Contract: Metrics

JMX MXBeans on the platform MBean server, readable by monitoring agents. Counters are cumulative since controller start; consumers derive rates.

`jenkins:type=AgentPool,name=<pool>`

| Attribute | Type | Meaning |
|---|---|---|
| `Agents`, `OnlineAgents`, `Ceiling` | gauge | Current values |
| `Enrollments` | counter | Successful enrollments; its rate gives enrollments per minute |
| `RefusalsByReason` | map of counters | Keyed by the error codes in [enrollment-api.md](enrollment-api.md#errors) |
| `HookCalls`, `HookFailures` | counter | |
| `HookLatencyMillisTotal`, `HookLatencyMillisMax` | counter, gauge | Average = total ÷ calls |
| `FirstBuilds`, `EnrollmentToFirstBuildMillisTotal`, `EnrollmentToFirstBuildMillisMax` | counter, counter, gauge | First executor task after a new enrollment |

`jenkins:type=AgentPools`

| Attribute | Type | Meaning |
|---|---|---|
| `Pools` | gauge | |
| `UnknownPoolRefusals` | counter | Attempts naming no existing pool |
| `ActiveHookCalls`, `OverloadedRefusals` | gauge, counter | Capacity signals |

No attribute contains a token, secret, address, agent name or fact. Beans are read-only, are removed with their pool, and do not exist when the feature is disabled.
