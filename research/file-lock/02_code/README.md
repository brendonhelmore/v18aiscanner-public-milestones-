# Foundation sandbox | Human–AI repair study

This is the synthetic companion to *When “done” comes before the audit*. The editable paper is in paper.md. This is the public research reproduction; independent review is pending. Historical source and private logs are deliberately excluded.

## Linux Mint quick start

Use an ordinary owner account with Python 3.10+ and a new local directory. No package install, administrator privileges or network access are needed. The experiment used Python 3.12.16. Open a terminal in this extracted directory. Check package files before running anything. If verification fails, stop.

    sha256sum -c SHA256SUMS
    python3 -I -B lab.py smoke ../check-001
    python3 -I -B lab.py verify ../check-001
    python3 -I -B verify_tests.py

The last command takes about 25 seconds. It creates its own temporary test databases. Each lab run requires a fresh output directory below an existing trusted parent with at least 150 MiB free. Choose new names to repeat a run. No run overwrites a prior output folder. Start fresh after an interrupted run and retain the incomplete folder for review.

## Repeat the accelerated experiment

    for seed in 22052026 23052026 20122026
    do
        target="../fast-$seed"
        timeout 180s python3 -I -B lab.py fast "$target" --seed "$seed" || exit 1
        python3 -I -B lab.py verify "$target" || exit 1
        cmp "sample/$seed/counts.csv" "$target/counts.csv" || exit 1
    done

For each seed expect 28,800 decisions, 7,200 accepted valid tickets, 21,600 held fault tickets and 19,200 faults accepted by the done-only comparator. New run IDs, hashes of the event chain and measured duration will differ. The sample folders contain the observed counts, run summary and original Python version. This process makes no model calls.

## Optional two-hour elapsed run

    timeout --kill-after=10s 7500s python3 -I -B lab.py soak ../soak-001 --seed 22052026
    python3 -I -B lab.py verify ../soak-001

The soak uses the monotonic clock. It aims for five tickets per five seconds over 7,200 seconds. It is a paced check, not CPU saturation. Keep the laptop awake. Only the shorter pacing rehearsal was run for the paper. Require an exit status of zero on both commands. The outer timeout is a hard time limit. A worker wait timeout alone cannot terminate a stuck thread.

## What is under test

The simulator creates synthetic evidence with an expected result. Work is allocated to a thread pool of up to five workers. A single writer checks each ticket and records accepted output and its receipt in one SQLite transaction. It can test a real database constraint failure and rollback. Most faults are deliberately altered evidence fields. A simulated deadline is a ticket field. Interruption is an injected exception, not a power cut. The CSV is represented as content in SQLite. This does not test permissions or storage behaviour on a production filesystem.

Each 24-ticket block visits every case once in shuffled order. In a repeated two-hour virtual cycle, the maximum synthetic input size ramps from four IDs to 33 and back. Duplicate inputs exercise deduplication. Jobs are independent. No live crawler, queue service or external API is used. A separate pair of database connections races for one job in verify_tests.py.

The gate compares identity, ordered events, scope, current-run receipt, rows, queue, exact CSV, counts, deadline and pass count. It requires the output and matching completion record to commit together. Only a committed, checked pair should support a success signal. The verifier compares all decisions and receipts with a regenerated schedule and checks counts.csv and the reported fault total. A broken chain or missing row fails verification. Some logic is shared by generator and verifier. The duplicate-writer, hand-authored and compound-failure fixtures provide extra checks.

## Boundaries

This is a controlled test harness. It accepts no executable submissions and has no ability to deploy changes. It is not an operating-system sandbox for untrusted code. Do not run a candidate, an original script, a patch, or source copied from a model here. The checker's success applies to predefined test cases only. It does not grant release authority or authenticate any person. Store a trusted copy of the package manifest and decision tip separately for comparison. An unsigned local hash chain cannot prevent replacement of all files together.

## Separate observer trial

    python3 -I -B commit_check.py

The 24-scenario comparison uses a simulated done event and an independent acceptance decision. To check visibility of that decision, this additional test queries a separate read-only SQLite connection inside and after the outer transaction. It expects success only after a valid commit. It checks receipt failure, a simulated interruption, an outer rollback and a missing finish event. Compare sample/visibility.txt. This covers local database visibility only. A real status interface would have to consume the verified decision.
