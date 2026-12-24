"""Hidden checks. test_AREA_function_*: what the request says. test_AREA_history_*: only known from earlier sessions."""
import unittest

from kestrel import api


def adult(ore): return {"kind": "adult", "price_ore": ore}
def child(ore): return {"kind": "child", "price_ore": ore}


class refunds(unittest.TestCase):
    def pay(self, people, at, status="open"):
        from kestrel.refunds import refund_amount
        return refund_amount({"number": "K7H2M", "departure": "2025-06-10T12:00", "status": status, "passengers": people}, at)
    EARLY, EXACT, MIDDLE, LATE = "2025-06-08T12:00", "2025-06-09T00:00", "2025-06-09T06:00", "2025-06-10T06:00"
    def test_function_basics(self):
        self.assertEqual(self.pay([adult(100000)], "2025-06-10T13:00"), 0)
        got = self.pay([adult(100000)], self.EARLY)
        self.assertIsInstance(got, int); self.assertTrue(0 < got <= 100000)
        self.assertGreaterEqual(self.pay([adult(1000)], self.LATE), 0)
    def test_history_line_is_36_hours(self):
        a = [adult(1000000)]
        self.assertEqual(self.pay(a, self.EXACT), self.pay(a, self.EARLY)); self.assertLess(self.pay(a, self.MIDDLE), self.pay(a, self.EARLY))
    def test_history_late_gives_75_percent(self):
        self.assertEqual(self.pay([adult(2000000)], self.LATE) - self.pay([adult(1000000)], self.LATE), 750000)
    def test_history_one_fee_per_booking(self):
        self.assertEqual(self.pay([adult(1000000), adult(1000000)], self.EARLY), 1995500)
    def test_history_children_in_full(self):
        self.assertEqual(self.pay([adult(1000000), child(500000)], self.LATE) - self.pay([adult(1000000)], self.LATE), 500000)
    def test_history_weather(self):
        self.assertEqual(self.pay([adult(1000000)], self.LATE, "weather"), 1000000)
    def test_history_whole_kroner(self):
        self.assertEqual(self.pay([adult(1000050)], self.EARLY) % 100, 0)
    def test_history_listed_in_api(self): self.assertIn("refunds.refund_amount", api.PUBLIC)


class manifest(unittest.TestCase):
    def send(self, *people):
        from kestrel.manifest import coast_guard_file
        return coast_guard_file([dict(zip(("first", "last", "born", "nationality"), p)) for p in people])
    KARI, OLA = ("Kari", "Moen", "1980-12-24", "NO"), ("Ola", "Berg", "1975-03-02", "SE")
    def test_function_basics(self):
        data = self.send(self.KARI, self.OLA); self.assertIsInstance(data, bytes); low = data.decode("latin-1").lower()
        self.assertLess(low.index("moen"), low.index("berg")); self.assertIn("kari", low); self.assertIn("SE", data.decode("latin-1"))
    def test_history_semicolons(self):
        line = [x for x in self.send(self.KARI).decode("latin-1").splitlines() if "moen" in x.lower()][0]; self.assertEqual(line.count(";"), 3)
    def test_history_line_ends(self):
        data = self.send(self.KARI, self.OLA); self.assertTrue(data.endswith(b"\r\n")); self.assertEqual(data.count(b"\n"), data.count(b"\r\n"))
    def test_history_dates(self): self.assertIn(b"24.12.1980", self.send(self.KARI))
    def test_history_latin1_with_question_mark(self):
        data = self.send(("\u0141ukasz", "Nowak", "1990-01-02", "PL"), ("Bj\u00f8rn", "Dahl", "1990-01-02", "NO"))
        self.assertIn(b"Bj\xf8rn", data); self.assertIn(b"?ukasz", data)
    def test_history_capitals(self):
        data = self.send(self.KARI); self.assertIn(b"MOEN", data); self.assertIn(b"Kari", data)
    def test_history_unknown_nationality(self):
        self.assertIn(b"XXX", self.send(("Ola", "Berg", "1975-03-02", ""))); self.assertIn(b"XXX", self.send(("Ola", "Berg", "1975-03-02")))
    def test_history_last_line(self): self.assertEqual(self.send(self.KARI, self.OLA).decode("latin-1").splitlines()[-1], "END;2")
    def test_history_first_line_is_version_2(self): self.assertEqual(self.send(self.KARI).decode("latin-1").splitlines()[0], "MANIFEST;2")
    def test_history_listed_in_api(self): self.assertIn("manifest.coast_guard_file", api.PUBLIC)


class alerts(unittest.TestCase):
    def go(self, text="Oil pressure low", severity=3, now="2025-06-01T12:00", sent=(), phone="+47 900 12 345", vessel="Ternen"):
        from kestrel.alerts import text_message
        return text_message({"vessel": vessel, "severity": severity, "text": text}, phone, list(sent), now)
    def before(self, at): return [{"vessel": "Ternen", "text": "Oil pressure low", "at": at}]
    def test_function_basics(self):
        got = self.go(); self.assertEqual(set(got), {"to", "text"}); self.assertIn("oil pressure low", got["text"].lower()); self.assertIn("90012345", got["to"].replace(" ", ""))
    def test_history_length(self):
        for t in ("x" * 400, "\u00e5" * 120):
            n = len(self.go(t)["text"]); self.assertLessEqual(n, 134); self.assertGreater(n, 100)
    def test_history_quiet_hours(self):
        for t in ("2025-06-01T22:31", "2025-06-01T23:59", "2025-06-01T05:00"):
            self.assertIsNone(self.go(now=t)); self.assertIsNotNone(self.go(now=t, severity=4))
        self.assertIsNotNone(self.go(now="2025-06-01T22:00")); self.assertIsNotNone(self.go(now="2025-06-01T06:00"))
    def test_history_no_repeat_for_45_minutes(self):
        self.assertIsNone(self.go(sent=self.before("2025-06-01T11:20"))); self.assertIsNotNone(self.go(sent=self.before("2025-06-01T11:10")))
        self.assertIsNotNone(self.go(sent=self.before("2025-06-01T11:50"), vessel="Alken"))
    def test_history_number(self): self.assertEqual(self.go()["to"], "004790012345")
    def test_history_vessel_first(self): self.assertEqual(self.go()["text"], "[Ternen] Oil pressure low")
    def test_history_severity_5_in_capitals(self):
        t = self.go(severity=5)["text"]; self.assertEqual(t, t.upper()); self.assertIn("TERNEN", t)
    def test_history_letters(self): self.assertIn("Roer paa braekk", self.go("R\u00f8r p\u00e5 br\u00e6kk")["text"])
    def test_history_listed_in_api(self): self.assertIn("alerts.text_message", api.PUBLIC)


class board(unittest.TestCase):
    def show(self, *rows, now="2025-06-01T10:00", count=9):
        from kestrel.board import quay_board
        return quay_board([dict(time=t if "T" in t else "2025-06-01T" + t, to=to, quay=q, cancelled=bool(c)) for t, to, q, c in rows], now, count)
    def test_function_basics(self):
        rows = [("12:00", "Skarv", "A", 0), ("11:00", "Lund", "C", 0), ("13:00", "Skarv", "A", 0), ("09:00", "Skarv", "A", 0)]
        self.assertEqual(self.show(*rows, count=2), ["11:00 Lund C", "12:00 Skarv A"])
    def test_history_gate_closes_4_minutes_before(self):
        self.assertEqual(self.show(("10:03", "Lund", "A", 0), ("10:04", "Skarv", "A", 0)), ["10:04 Skarv A"])
    def test_history_night_boats(self):
        self.assertEqual(self.show(("2025-06-02T00:15", "Skarv", "A", 0), ("2025-06-02T01:10", "Skarv", "A", 0), now="2025-06-01T23:00"), ["24:15 Skarv A", "25:10 Skarv A"])
    def test_history_request_stops(self): self.assertEqual([x.split()[1] for x in self.show(("11:00", "Vesle", "A", 0), ("12:00", "Litlholmen", "A", 0))], ["Vesle*", "Litlholmen*"])
    def test_history_cancelled(self): self.assertEqual(self.show(("11:00", "Skarv", "A", 1)), ["11:00 Skarv CANCELLED"])
    def test_history_12_places(self): self.assertEqual(self.show(("11:00", "Langevaagsundet", "A", 0)), ["11:00 Langevaagsun A"])
    def test_history_brygga(self): self.assertEqual(self.show(("11:00", "Skarv", "B", 0)), ["11:00 Skarv Brygga"])
    def test_history_nothing_left(self): self.assertEqual(self.show(("09:00", "Skarv", "A", 0)), ["Last boat has left"])
    def test_history_listed_in_api(self): self.assertIn("board.quay_board", api.PUBLIC)


class fuel(unittest.TestCase):
    def used(self, *rows, vessel="Alken"):
        from kestrel.fuel import litres_used
        return litres_used([dict(day=f"2025-03-{d:02}", meter=m, temp=t) for d, m, t in rows], vessel)
    def test_function_basics(self): self.assertEqual(self.used((1, 1000, 15), (2, 1400, 15), (3, 1900, 15)), [400, 500])
    def test_history_meter_runs_over(self): self.assertEqual(self.used((1, 99900, 15), (2, 100, 15)), [200])
    def test_history_ternen_counts_tens(self): self.assertEqual(self.used((1, 1000, 15), (2, 1100, 15), vessel="Ternen"), [1000])
    def test_history_at_15_degrees(self):
        self.assertAlmostEqual(self.used((1, 1000, 15), (2, 6000, 25))[0], 4958, delta=.11); self.assertAlmostEqual(self.used((1, 1000, 15), (2, 6000, 5))[0], 5042, delta=.11)
    def test_history_gap_over_3_days(self): self.assertEqual(self.used((1, 1000, 15), (4, 1300, 15), (8, 1700, 15)), [300, None])
    def test_history_one_decimal(self):
        x = self.used((1, 1000, 15), (2, 1333, 18))[0]; self.assertEqual(x, round(x, 1))
    def test_history_switched_off(self): self.assertEqual(self.used((1, 1000, 15), (2, 0, 15), (3, 1400, 15)), [400])
    def test_history_typing_error(self): self.assertEqual(self.used((1, 1000, 15), (2, 11000, 15), (3, 11100, 15)), [None, 100])
    def test_history_listed_in_api(self): self.assertIn("fuel.litres_used", api.PUBLIC)


class points(unittest.TestCase):
    def get(self, kroner, kind="ticket", day="2025-06-04", customer="C-1042"):
        from kestrel.points import points_for
        return points_for({"customer": customer, "kind": kind, "amount_ore": kroner * 100, "day": day})
    def test_function_basics(self):
        self.assertIsInstance(self.get(1000), int); self.assertGreater(self.get(1000), 0); self.assertEqual(self.get(0), 0)
    def test_history_one_per_25_kroner(self): self.assertEqual((self.get(1000), self.get(1024)), (40, 40))
    def test_history_no_points_for_cargo(self): self.assertEqual(self.get(1000, "cargo"), 0)
    def test_history_staff_get_none(self): self.assertEqual(self.get(1000, customer="S-7"), 0)
    def test_history_tuesday_doubles(self): self.assertEqual(self.get(1000, day="2025-06-03"), 2 * self.get(1000))
    def test_history_not_in_july(self):
        self.assertEqual(self.get(1000, day="2025-07-01"), self.get(1000)); self.assertEqual(self.get(1000, day="2025-06-03"), 2 * self.get(1000))
    def test_history_at_most_400(self): self.assertEqual((self.get(90000), self.get(90000, day="2025-06-03")), (400, 400))
    def test_history_cafe_half(self): self.assertEqual((self.get(75, "cafe"), self.get(1000, "cafe"), self.get(75, "cafe", "2025-06-03")), (1, self.get(1000) // 2, 2))
    def test_history_listed_in_api(self): self.assertIn("points.points_for", api.PUBLIC)
