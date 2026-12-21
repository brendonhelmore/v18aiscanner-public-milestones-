# When “done” comes before the audit

A repair following an indentation fault could announce completion even when the audit call and returned summary were absent. A fresh AI-assisted synthetic repair retained the obligations but did not fix premature completion signaling.

| Outcome | Done-only rule | Strict audit rule |
|---|---:|---:|
| Valid accepted (21,600) | 21,600 | 21,600 |
| Faulty accepted (64,800) | 57,600 | 0 |
| Fault types held (18) | 2 | 18 |

The three schedules represent 24 simulated hours, not 24 elapsed hours or independent model answers. The recorded 11 additional tests passed; the two-hour elapsed soak and independent human review are not completed.

**Pin rules:** Trace the decision; review the fix blind; require the result and matching audit receipt to be saved before announcing success.

Brendon Helmore set the audit requirement and requested blind comparison. ChatGPT assisted with reconstruction, review, simulation, analysis and writing. Historical release HOLD. Public research disclosure approved separately.
