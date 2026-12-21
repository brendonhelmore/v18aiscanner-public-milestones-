# Dream Testing Team — File Lock research
Brendon Helmore | v18aiscanner | Public research release, 21 December 2026

**Scope:** a public-safe, synthetic reproduction of a human–AI software repair and audit-gating study. This is not the historical File Locker production source, an independent peer-reviewed result, or a production release.

## Research findings
Three accelerated schedules contain 86,400 designed software checks. Both rules accepted 21,600 valid cases. The done-only comparator accepted 57,600 of 64,800 injected faults; the stricter audit gate accepted zero and held all 64,800. Eighteen fault types were represented. Repeated designed scenarios are not independent AI responses or measurements of general AI reliability.

- [Original prompt excerpts and test chronology](PROMPTS.md)
- [Public research paper](02_code/paper.md)
- [Reproduction instructions and source](02_code/README.md)
- [Summary and interpretation](SUMMARY.md)
- [Recorded test decision](03_testing/DECISION.md)
- [Peer-review protocol](05_peer/REVIEW.md)

The archive manifest was checked before preparing this release. Synthetic counts, source and test evidence are available for review. Historical production remains HOLD. External human review and the full two-hour elapsed soak remain pending.

## Privacy and reuse
Private source archives, full conversation transcripts, private cognitive records and personal assessment material are excluded. The public paper is redacted, and the summary is restated as Markdown rather than publishing the private review PDF. No new reuse license is granted by this publication; licensing beyond public visibility remains to be decided by the rights holder. No institutional or sponsor endorsement is asserted.

Verify public files with `sha256sum -c SHA256SUMS` from this directory. The code uses Python standard-library modules and synthetic data only. Do not execute historical project code.
