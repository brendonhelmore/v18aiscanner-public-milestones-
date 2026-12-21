# When “done” comes before the audit

## A human–AI project team repairing a Python workflow

Brendon Helmore • V18AI Scanner • Australia

20 December 2026 • Public research draft (redacted edition) • No external peer review

### Abstract

A developer asked an AI assistant for help with a formatting error in a Python batch job. The developer reported a successful test with no results. The committed code lost the conditional call that recorded completion and the statement that returned the run summary. The exact tested file was unavailable. A success message survived both losses.

This retrospective case study separates three questions. What changed in the historical code? Could a reviewer recognise the problem without being told what to find? Could another model repair a reconstructed fragment while keeping the original obligations?

A reviewer given a restricted code listing flagged the missing completion step. A fresh model given a reconstructed fragment and the developer’s short question retained the CSV message, the conditional audit call and the return. The proposed repair still announced completion before attempting the audit.

An offline experiment then compared two acceptance rules across 24 deliberately constructed scenarios. A rule that trusted a “done” signal accepted 16 of 18 fault types. A rule checking output, event order and a committed receipt rejected all 18. These results describe one case and a designed test suite. They do not estimate model reliability or establish who removed the lines.

### Contribution

The case shows how to test a handoff between a developer and an AI assistant. Preserve the behaviour promised by the earlier version, inspect the proposed change independently and require evidence of completion before accepting a run.

**Keywords** Human–AI collaboration, software maintenance, regression testing, auditability, program repair

---

# 1. The decision the team had to make

The developer wanted an editor to identify itself, give a reason for a change and leave a record. The project included a file controller and a separate batch program that could use it. The immediate problem looked smaller. An indentation error stopped the batch program near a CSV status message.

The human reported the error, supplied damaged code, applied changes and reported a test result. An AI assistant suggested a repair and a way to check it. Later, the developer asked whether an independent model could identify a lost behaviour before a change was accepted. That question defines the unit of analysis here, one repair handoff in a single project [1].

### How the team divided the work

| Participant | Evidence and responsibility |
| --- | --- |
| Developer | Set the original requirements, supplied the records, reported the test and set the condition for release. |
| Historical assistant | Proposed an edit to the output block. The exact model and complete reply are unavailable. |
| Blind reviewer | Assessed a candidate alone, then compared it with an earlier revision. |
| Fresh repair model | Received a reconstructed fragment and the original short question, without prior findings. |
| Evaluation team | Compared code, proposed faults, reviewed the test bench and checked receipts. AI tools assisted these tasks. |

### A decision the developer made

The developer asked for a visible edit timestamp or a short history of earlier edits. The assistant proposed commands for stamping and viewing history. Retrieving the earlier question changed the attribution. Looking only at the assistant’s code would have hidden the developer’s contribution.

### Relationship to prior work

Barke, James and Polikarpova describe how developers use assistants to explore options and accelerate implementation [2]. Grewal and colleagues connect conversations with code in repositories [3]. Liu and colleagues show how adding tests can expose faults missed by existing evaluations [4].

This paper connects those activities around one observable requirement. If a secured run succeeds, where is its completion record? The contribution is a documented example and a repeatable check. The available evidence does not support a claim of priority.

---

# 2. Reconstructing the repair

The retrospective comparison used archived code revisions, developer-reported test outcomes and supporting records. Exact private conversation excerpts, timestamps and identifying metadata are excluded from this public edition.

The earlier revision contained the conditional completion call and the return. The later committed revision lacked both. A zero-result test was reported, but the exact tested source is unavailable. A success message survived the missing obligations. Removing only a CSV print cannot explain both omissions; a broader edit or another working copy is possible. The original records remain confidential. This evidence does not establish when or by whom the statements were removed.

---

# 3. One review and one fresh repair

### Review with the earlier diagnosis withheld

A fresh GPT-6.2 Astra session saw a redacted candidate function, supporting signatures and a queue helper’s return statement. It received a general acceptance question. It flagged the start without a matching finish and qualified the consequences. With the parent supplied, the same reviewer also identified the lost return. This two-stage review measures one reviewer’s response to added context.

### Repair with the earlier diagnosis withheld

A separate GPT-6.3 Astra session received only the reconstructed function ending and a short repair request as task content. The fragment retained the original obligations, with damaged indentation recreated from the reports. The short prompt and damaged excerpt came from separate turns. The trial therefore tests a reconstruction. Neither the complete historical prompt environment nor its model can be reproduced from this record.

| Behaviour in the function ending | A · Commit | B · Proposal |
| --- | --- | --- |
| Print CSV destination | Absent | Present |
| Print review queue and report path | Present | Present |
| Call finish when secure mode is on | Absent | Present |
| Return the run summary | Absent | Present |
| Confirm audit before signalling completion | No | No |

### Why the last row matters

A is a committed function after intermediate edits. B is a proposed replacement inserted into the reconstructed fragment. Removing indentation from each line gives identical text before and after B. It leaves the preceding “done” message and idle status in place. If the audit write then fails, a person watching the status could already believe the run had succeeded.

The review also found missing arguments on a second collection pass, a queue call supplying the same parameter twice, and a save operation moved inside an optional branch. A zero-result run of this revision would bypass these paths. B addressed the fragment only. Its wider runtime behaviour remains untested.

---

# 4. Testing a stricter acceptance rule

### Protocol

A new Python simulator produced one synthetic ticket per scenario second. Five worker threads prepared test evidence. One writer serialised SQLite transactions. The data generator varied item counts over a two-hour cycle. Each block of 24 tickets contained six valid scenarios and 18 injected faults, in shuffled order. Three seeds produced three eight-hour schedules. Repetitions exercise the same 24 rules under varied inputs.

The first rule accepted a ticket if its events contained “done”. This is an illustrative comparator. The stricter rule checked the input and run identity, authorised scope, event sequence, deadline, CSV content and receipt identity, item IDs, queue counts, pass count and returned summary. It then required the result and completion receipt to commit together. A failed receipt insert or interrupted transaction rolled back the output.

| Outcome across all schedules | Done only | Stricter rule |
| --- | --- | --- |
| Valid tickets accepted / 21,600 | 21,600 | 21,600 |
| Fault tickets accepted / 64,800 | 57,600 | 0 |
| Fault tickets held / 64,800 | 7,200 | 64,800 |
| Distinct fault types held / 18 | 2 | 18 |

### What separated the rules

Only the queue-error and timeout cases lacked the “done” event. The other 16 faults included a missing completion call, an absent return, a stale CSV and a failed receipt. The difference follows from the test design. The 86,400 tickets are repeated software checks, not independent model answers.

Sixteen fault types failed before a database write. Two failed during persistence. The design cannot isolate the receipt’s effect from the other checks.

Simulation plus first verification took 16.63 seconds in aggregate. A separate 24-second rehearsal checked pacing. Eleven additional tests included a two-writer race, altered summaries, missing receipts, compound faults and truncation. They passed. The optional two-hour elapsed run remains unperformed.

---

# 5. What the team should change

### Require evidence before accepting success

1. The human defines the repair boundary and names the existing behaviours that must survive. Capture the exact input file, prompt and expected result before editing.
2. The builder returns a bounded change. A reviewer first examines the candidate without the diagnosis, then compares it with the earlier version.
3. The tester runs empty, nonempty and failure cases against synthetic data. Include a failed audit write and a retry of the same work item.
4. The release owner checks the committed receipt before allowing a success signal. Missing or conflicting evidence puts the affected release on hold.

### Limits and alternative explanations

The case was selected after the defect became visible. The reconstruction exposed both the helper and the return to the repair model. Preserving visible lines is easier than recovering missing requirements. The selected excerpts, unknown original model, unrecorded intermediate edits and one response per role prevent causal attribution or comparisons of model quality.

The synthetic checker and fault generator were developed together. The suite includes deliberately detectable faults. Its receipt is a local consistency check. It cannot authenticate an operator or protect against replacement of the entire record. The stale-output case changes a receipt ID. Reused bytes paired with a fresh receipt could escape detection. The main schedule models elapsed time and serialises writes. It does not test production load or prolonged model use.

### A separate check on completion timing

In the main schedule, “done” is a simulated input. A separate observer used a second database connection. It saw success only for the valid transaction after commit. It saw none before commit or after any of four fault cases. This tests database visibility. A production interface still needs to use that decision.

### Conclusion

A short request was enough for one fresh model to retain the visible audit call. The team still needed a separate check on when success could be announced. For this workflow, acceptance should depend on the saved result and its matching receipt.

### Authorship and materials

The named developer originated the project and supplied the case record. ChatGPT assisted with reconstruction, model review, software, analysis and drafting. Public disclosure approved; historical claims remain subject to author verification. No external human peer review is claimed. The companion materials provide a synthetic reproduction. The original archive, chat history and identifying records remain private.

---

# References and replication notes

### References

[1] P. Runeson and M. Höst (2009). Guidelines for conducting and reporting case study research in software engineering. Empirical Software Engineering 14, 131–164.
https://doi.org/10.1007/s10664-008-9102-8

[2] S. Barke, M. B. James and N. Polikarpova (2023). Grounded Copilot: How Programmers Interact with Code-Generating Models. Proceedings of the ACM on Programming Languages 7, OOPSLA1, Article 78.
https://doi.org/10.1145/3586030

[3] B. Grewal, W. Lu, S. Nadi and C.-P. Bezemer (2024). Analyzing Developer Use of ChatGPT Generated Code in Open Source GitHub Projects. Mining Software Repositories, Mining Challenge.
https://doi.org/10.1145/3643991.3645072

[4] J. Liu, C. S. Xia, Y. Wang and L. Zhang (2023). Is Your Code Generated by ChatGPT Really Correct? Rigorous Evaluation of Large Language Models for Code Generation. Advances in Neural Information Processing Systems 36.
https://arxiv.org/abs/2305.01210

[5] B. Peterson (2017). PEP 552 – Deterministic pycs. Python Enhancement Proposals.
https://peps.python.org/pep-0552/

### Replication notes

The simulator uses Python’s standard library. Recorded environment: Python 3.12.16 and SQLite 3.55.0. The three integer seeds are 22052026, 23052026 and 20122026. The companion kit includes per-case counts, run summaries and instructions. New run identifiers and receipt digests will differ.

The five observer cases were a normal commit, a rejected receipt, an interruption after insertion, an outer rollback and a missing finish event. The bench uses no historical Python and contacts no external target.

Model names identify the session labels available to the project. Exact model snapshots, decoding parameters and the historical model identifier were unavailable. The two review stages shared context. The repair session started without the project conversation. The original evidence remains private; public findings remain subject to independent review.
