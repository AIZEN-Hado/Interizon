"""Bayes risk for a single candidate memory claim with optional evidence."""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class Loss:
    wrong_write: float = 12
    missed_update: float = 5
    defer: float = 1
    read: float = 0.4

    def __post_init__(self):
        if any(not isfinite(cost) or cost < 0 for cost in vars(self).values()):
            raise ValueError("Losses must be finite and nonnegative")


def probability(value):
    if not 0 <= value <= 1:
        raise ValueError("Expected a probability in [0, 1]")
    return value


def posterior(p, likelihood_true, likelihood_false):
    """Posterior given an observed signal and its conditional likelihoods."""
    probability(p)
    mass = p * probability(likelihood_true) + (1 - p) * probability(likelihood_false)
    return (p * likelihood_true / mass if mass else p), mass


def decide(p, loss=Loss(), signal=None):
    """Minimize expected loss. Signal is (sensitivity, false-positive rate).

    A read is only proposed. Call again with the observed posterior and
    no signal after retrieving evidence. No journal writes occur here.
    """
    p = probability(p)
    risks = {
        "defer": loss.defer,
        "keep": p * loss.missed_update,
        "commit": (1 - p) * loss.wrong_write,
    }
    if signal is not None:
        tp, fp = signal
        post_yes, mass_yes = posterior(p, tp, fp)
        post_no, mass_no = posterior(p, 1 - tp, 1 - fp)
        risks["read"] = loss.read + sum(
            mass * decide(post, loss)[1]
            for post, mass in ((post_yes, mass_yes), (post_no, mass_no))
        )
    action = min(risks, key=risks.get)
    return action, risks[action]
