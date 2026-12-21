# Research log

Run the experimental scripts with Python 3.12 after installing requirements.txt.
The original baseline is standard library only. All examples are synthetic.
No model downloads, external APIs or GPU are required for these experiments.

1. Run python eval_grounding.py. The 1,000 fixtures cover 20 verbs, 10 patterns
   and 5 entity draws per cell. The grammar and two verb forms per predicate
   are supplied. Exact recognition gets 600 correct and trigram recovery 642.
   These are template trials with a known name inventory, not independent human text.
2. Run python learned.py. A logistic role classifier and single substitution
   correction get 900 correct on the same pilot after error inspection.
   Ten substitutions silently mislabel real words such as trailed and held.
   Keep correction disabled on authoritative writes. All experimental parsers
   run separately from the persistent ledger.
3. Run python probe.py. A second 1,000 examples cover five patterns using
   the same verbs and names with correction disabled. The parent commit before
   the contraction fix scored 600 correct, 200 polarity errors and 200 abstentions
   (probe.json). The current run targets those errors (probe_after.json).
   The revised score is a regression check only. Before deployment gather
   independently authored, blind test sentences, multi-clause negatives and
   ambiguous entities. Require 85% exact frames and below 1% polarity errors.
4. Run python hierarchy.py. Average linkage on Hamming distance from 700 training
   actors orders 1,024 leaves. Evaluate on 300 disjoint actors. Random bit flips
   perturb 32 hidden preference groups. Counts give exact modeled snapshot payload
   lengths including a 4,096-byte permutation where needed, excluding shared
   schema, raw history and training cost. Timing measures size calculation,
   not serialization. This experiment checks permutation inversion. Unit tests
   check the actual codec separately at 64 leaves. Correlation ordering saves
   over 30% at 0 and 1% flips, but misses that target at 10% and 50%.
   Next compare against an MDL optimizer on multiple seeds and measure update cost.
5. Completed initial temporal SQL control (see SCALE.md) at 10k, 100k and 1M observations. Mix 35% current,
   20% past, 20% category, 15% reversals, 10% graph traversal. Compare materialized
   SQL counts too. Require identical results, at least 2x faster category p95
   and at most 2x write cost. Then run dense and conversational controls.
