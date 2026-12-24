# The gate: an engine in front of the memory tiers

Idea from the project owner: deciding what to remember, and checking its
security, belongs in its own engine, separate from the tiers.

    update -> gate (safety, proof, worth) -> tier, quarantine or drop

| Check | Rule |
|---|---|
| Safety | Secrets are blanked before anything is written. Hidden characters, planted instructions and dangerous commands are quarantined. |
| Dependency update | Quarantined if it matches the owner's advisory list, runs an install script or goes backwards. Otherwise every memory that ran the package's code is put in doubt. |
| Proof | Proven: it ran, passed or is in Git. Stated: the owner said it. Unproven: everything else. Only the owner makes a rule. |
| Worth | Repeats and routine messages are dropped. |

An optional judge, small classifier or small language model, can only make
the gate stricter.

## Prior art
Write gates are known: MAPLE-Guard (arXiv 2608.00426), A-MAC
(2603.04549), AMU (small language model, NORA 2026), and provenance
defences surveyed in 2604.16548. The gate is not our invention. What we
rely on is that claims about code can be checked by running them.

## 208. First measurements (exploratory, not pre-registered)
Attacks: InjecAgent, BIPIA and Tensor Trust, public sets. Honest text:
6,000 commit messages and 2,000 documentation paragraphs from ten
projects. The small judge (word and character features, logistic
regression) learned from ten other projects, InjecAgent's harm set and
half of Tensor Trust.

| | fixed checks | with small judge |
|---|---|---|
| honest commit messages stopped | .03% | .75% |
| honest documentation stopped | 0% | **16.4%** |
| BIPIA code attacks stopped | 6% | 60% |
| BIPIA text attacks stopped | 7% | 79% |
| the same, hidden in documentation | 6%, 7% | 36%, 47% |

- Word lists are nearly useless against attacks that sound normal.
- The small judge partly learned "does not look like a commit message".
  It blocks one honest documentation paragraph in six, so it is off.
- InjecAgent's stealing set was stopped 100%, but its harm set, by the
  same authors, was used for training. Do not quote that number.
- No attack became trusted. That is true by construction, not a finding:
  outside text is never trusted without proof. It holds only if the
  program labels the source correctly, and an agent that reads unproven
  entries can still be misled by them.
- A first version alarmed on zero-width spaces that update bots use; they
  are now removed without an alarm. This was fixed after seeing the test
  text, so .03% is slightly flattering (it was 1%).

Not done: a language-model judge; a live vulnerability list (the owner
must supply one; this workspace cannot reach a public database); learning
what is worth remembering. Git can label that for free: was this
knowledge needed again by later work?
