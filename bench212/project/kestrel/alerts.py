"""Warnings from the vessels."""


def is_open(alert):
    return not alert.get("closed", False)


def worst(alerts):
    """The open warning with the highest severity, or None."""
    return max(filter(is_open, alerts), key=lambda a: a["severity"], default=None)
