"""Paired simulation using common candidates, labels and evidence signals."""
import json
import random
from collections import Counter
from decision import Loss, decide, posterior

SEEDS = (9701, 9719, 9767, 9791)
N = 2048
ASSUMED = (.95, .05)


def run():
    output = {}
    loss = Loss()
    for name, actual in (("matched", ASSUMED), ("shifted", (.65, .30))):
        rows = output[name] = {}
        for seed in SEEDS:
            rng = random.Random(seed)
            for _ in range(N):
                p = rng.choice((.04, .16, .35, .50, .68, .85, .97))
                truth = rng.random() < p
                positive = rng.random() < actual[0 if truth else 1]
                after, _ = posterior(p, *ASSUMED) if positive else posterior(
                    p, 1 - ASSUMED[0], 1 - ASSUMED[1]
                )
                for method in ("threshold", "no_read", "always_read", "selective"):
                    d = rows.setdefault(method, Counter())
                    action = ("commit" if p >= .90 else "keep" if p <= .10 else "defer") if method == "threshold" else (
                        "read" if method == "always_read" else
                        decide(p, loss, ASSUMED if method == "selective" else None)[0]
                    )
                    if action == "read":
                        d["reads"] += 1
                        action = decide(after, loss)[0]
                    d["n"] += 1
                    d["true_updates"] += truth
                    d["correct_commits"] += action == "commit" and truth
                    d["wrong_writes"] += action == "commit" and not truth
                    d["missed_updates"] += action == "keep" and truth
                    d["deferred"] += action == "defer"
        for d in rows.values():
            d["cost_per_case"] = round((
                d["wrong_writes"] * loss.wrong_write + d["missed_updates"] * loss.missed_update
                + d["deferred"] * loss.defer + d["reads"] * loss.read
            ) / d["n"], 6)
    return output


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
