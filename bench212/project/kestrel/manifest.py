"""Who is on board."""


def count_on_board(passengers):
    return sum(1 for p in passengers if p.get("boarded", True))


def by_surname(passengers):
    return sorted(passengers, key=lambda p: (p["last"], p["first"]))
