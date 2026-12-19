import unittest
from boot_lab import OS, State, read, select


class Handoff(unittest.TestCase):
    def commit(self, record):
        self.record = record
        return True

    def test_both_directions_once(self):
        for origin, target in (OS, OS[::-1]):
            self.record = State(origin).request(origin).encode()
            self.assertEqual(select(self.record, OS, self.commit), target)
            s = read(self.record)
            self.assertFalse(s.once)
            with self.assertRaises(ValueError):
                s.acknowledge(origin, 1)
            with self.assertRaises(ValueError):
                s.acknowledge(target, 0)
            self.record = s.acknowledge(target, 1).encode()
            self.assertEqual(select(self.record, OS, self.commit), origin)

    def test_power_loss_after_commit_and_loop(self):
        self.record = State("oneos").request("oneos").encode()
        def interrupt(record):
            self.record = record
            raise OSError("interrupted after commit")
        self.assertEqual(select(self.record, OS, interrupt), "recovery")
        self.assertEqual(select(self.record, OS, self.commit), "oneos")
        self.assertEqual(read(self.record).failures, 1)
        self.assertEqual(select(self.record, OS, self.commit), "recovery")
        self.assertEqual(read(self.record).failures, 2)
        self.assertEqual(select(self.record, OS, self.commit), "recovery")
        with self.assertRaises(ValueError):
            read(self.record).request("windows")

    def test_missing_target_or_commit(self):
        journal = State("windows").request("windows").encode()
        self.assertEqual(select(journal, OS, lambda _: False), "recovery")
        self.assertEqual(select(journal, {"windows"}, self.commit), "recovery")
        self.assertTrue(read(self.record).recovery)

    def test_torn_journal(self):
        record = State("oneos").encode()
        for i in range(len(record)):
            for damaged in (record[:i], record[:i]+bytes([record[i]^1])+record[i+1:]):
                self.assertEqual(select(damaged, OS, lambda _: self.fail()), "recovery")

    def test_ack_resets_failure_count(self):
        self.record = State("oneos").encode()
        for _ in range(2):
            self.assertEqual(select(self.record, OS, self.commit), "oneos")
        s = read(self.record)
        self.assertEqual(s.failures, 1)
        self.assertEqual(s.acknowledge("oneos", 2).failures, 0)


if __name__ == "__main__":
    unittest.main()
