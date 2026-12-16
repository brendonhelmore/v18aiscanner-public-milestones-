# V18AI_SCANNER — BONANZA: Expansion Under Control

**Status: PROPOSED ARCHITECTURE — NOT YET TESTED**  
**Design conversation:** 16 December 2026  
**Public milestone:** 17 December 2026 (Australia/Melbourne)

This Dream Run milestone records Brendon Helmore's proposed approach to scaling specialist software workers under a common control architecture. It is a design milestone, not a completed implementation, validated scaling benchmark, or claim of production readiness.

## Design principle

**Expand capacity, not operational authority.**

Establish the concept foundation, review risks and failure modes, design controls, implement, test, and preserve the accepted checkpoint. The proposed architecture aims to scale lawful, authorized specialist data processing without expanding the permissions granted to individual workers.

## Proposed BONANZA scaling trials

| Stage | Proposed concurrent workers | Relative to baseline |
|---|---:|---:|
| S1 | 5 | 1× |
| S2 | 10 | 2× |
| S3 | 20 | 4× |
| S4 | 40 | 8× |

Use a fixed, isolated synthetic or authorized offline reference workload. Hold acceptance criteria constant across stages. Progression requires explicit operator approval and successful validation at each stage. Scaling depends on hardware capacity and measured behavior; eight times the worker count does not imply eight times the throughput.

## Proposed control architecture

- **Control Room:** operator-approved workload, resource budgets, and explicit start, stop and restart authority.
- **KING KONG / Commander:** coordination within assigned permissions; no independent expansion of authority.
- **WATCHDOG:** independent limits, fault containment and fail-closed stop conditions.
- **Lead Memory and ledger:** bounded work admission, exclusive packet ownership, duplicate prevention, checkpointing and traceability.
- **Specialist teams:** isolated assignments, restricted permissions and measurable outputs.
- **Recovery:** preserve original inputs, evidence and output; no replay or restart outside approved scope.

## Proposed acceptance measurements

Measure throughput, latency, resource consumption, bounded queue growth, input/output reconciliation, duplicated or omitted work, packet ownership, ledger consistency, fault containment, shutdown response and checkpoint recovery. Record build, configuration and input identities. Report failures alongside results.

No historical code execution, network activity or real-world discovery is authorized by this design record. No private historical datasets, targets or credentials are included.

## Evidence status

The earlier ContentScanner and Lead Memory development provides historical context; this public milestone records the present design proposal only. It does not establish that the proposed 5-, 10-, 20- or 40-worker stages have been implemented, run or passed. Historical feeds and results are not treated as validated benchmark inputs. The earlier expansion conversation has not been independently recovered.

**Next milestone:** an explicitly approved offline baseline and documented acceptance results, followed by staged scaling only if the evidence supports it.

**V18AI_SCANNER**  
Specialist Intelligence Discovery & Digital Asset Protection

https://www.v18aiscanner.com
