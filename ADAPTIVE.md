# Versioned adaptive checkpoints

This experiment tests lossless storage of evolving preference states. It does
not change query semantics or induce new facts. Learned groups are storage
coordinates only. The immutable SQLite journal remains authoritative.

## Reproduce

Use Python 3.12 and the pinned packages in requirements.txt. Run

    python -m unittest -v
    python stream.py > hybrid.jsonl
    python stream_report.py

The older stream.jsonl is the five-policy pilot at commit b1fa876.
The final comparison reruns all eight policies on the same generated data.
Use trusted archives only. Example for a single writer with a stable actor list

    from branch import Ledger
    from checkpoints import Checkpoints, read_checkpoints
    db = Ledger()
    cp = Checkpoints(["ada", "ben"], db.depth)
    db.write_memory("ada likes x1", "ada", 3)
    cp.capture(db)
    db.write_memory("ada hates x1", "ada", 7)
    cp.capture(db)
    cp.save("history.bl")
    assert [int(rows["ada"][1]) for _,rows in read_checkpoints("history.bl")] == [1,2]
    db.db.close()

The export wrapper stores actor order, tree depth and journal ID cutoffs.
Only x0 through x(2**depth - 1) preferences for selected actors are included.
The wrapper scans the ledger and rewrites the archive on save. These costs
are outside the codec benchmark. It is a snapshot sidecar, not a replacement
for source text, graph edges, timestamps or proof records.

## Algorithm

A frame X has r actors and c fixed items. Map positive, negative, unknown,
contested to 0,1,2,3. Split into low and high bitplanes. If needed, cluster
item columns with average linkage on normalized Hamming distances over all
four states. Cut at 0.30 and canonicalize group IDs by first member. For
each actor and group compute its low-bit majority, resolving ties to zero.
Store majority bits, XOR errors and any high plane, packed and compressed
with zlib level 6. XOR with the same majority exactly restores the low bit.
This predictor has no authority to assert a group preference.

A new layout costs the compressed little-endian uint16 group vector once.
Later references use a version ID. The archive includes a 12-byte header and
a 13-byte frame header per step. Each frame can instead use packed raw bytes
or compressed packed bytes. Hybrid also considers XOR against the last
reconstructed frame, packing the difference in one or two bitplanes.
Skip clustering if that delta costs under half the plain payload.
Otherwise propose refitting if low-bit error rises by over four percentage
points since adoption or any two group centers disagree in under 8% of rows
(for 2–128 groups). Retry three frames after an unsuccessful proposal.
Accept a new layout only when its payload plus incremental layout cost beats
the best available current-frame encoding. No future data is consulted.
The learned cutoff and triggers are engineering choices. The same synthetic
families informed the revision, so results are exploratory.

An ordinary transform takes O(rc + c log c) including sorting. Checking
merges costs O(rg²) for g groups up to the cap. Full refitting takes O(rc²)
for pair distances and O(c²) linkage memory. This will not scale to a million
columns. Recovery streams frames in order and retains the preceding matrix
and distinct layouts. Long delta chains need restart points for fast seeks.

## Results

Each scenario has five seeds 101–105, each with twelve 128-by-512 matrices.
The input has 16 uneven latent groups, 7.5% independent flips and 2.5% of
cells replaced by unknown or contested. The shift scenarios alter group
membership, flip probability or persistence. See stream.py for the generator.
All 280 complete archives were decoded from bytes and checked elementwise,
including 3,360 frames from 420 distinct input frames across eight policies.

Median bytes for a complete stream including layout metadata

| Stream | Plain | Frozen groups | Refit every frame | Delta | Hybrid |
|---|---:|---:|---:|---:|---:|
| Stable | 128896 | 82444 | 82444 | 128896 | 82444 |
| Abrupt shift and return | 128893 | 101811 | 82890 | 128893 | 82890 |
| Gradual shift | 128818 | 113678 | 87034 | 128818 | 89789 |
| Split and merge | 128476 | 93414 | 83955 | 128476 | 83955 |
| Temporary noise | 129088 | 92805 | 98289 | 129088 | 92805 |
| Random | 129659 | 129659 | 129659 | 129659 | 129659 |
| Persistent | 129419 | 104245 | 118151 | 38155 | 34656 |

The other three controls are zlib on reordered columns with frozen or
recomputed order, and the initial error-only trigger. The initial trigger
missed merges because a group can retain low internal error when it starts
moving with another group. The new method tracked 16, 32 and 8 groups at
frames 0, 4 and 8 on all five seeds. On the gradual shift it used 3.17%
more bytes than refitting at every step. In persistent streams, delta alone
explains most of the gain. The hybrid saved 9.17% over delta there.
Across all streams hybrid averaged 3 fits and 8.87 ms per frame versus 12
fits and 20.62 ms for always rebuilding. Plain averaged 1.41 ms and delta
2.88 ms. Times include candidate construction and encoding, exclude decode,
persistence and data generation, and vary by host. No claim about end-to-end
agent speed or language generalization follows from this experiment.

Next evaluate independently sourced language and real update traces. Treat
the codec as optional until it improves total memory at comparable query cost.
