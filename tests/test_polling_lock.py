import unittest
from unittest.mock import Mock

from app.services.polling_lock import acquire_polling_lock, release_polling_lock


class FakeResult:
    def __init__(self, value):
        self.value = value

    def scalar(self):
        return self.value


class FakeConnection:
    def __init__(self, values):
        self.values = iter(values)
        self.commits = 0
        self.closed = False
        self.executed = []

    def execute(self, statement, params):
        self.executed.append(params)
        return FakeResult(next(self.values))

    def commit(self):
        self.commits += 1

    def close(self):
        self.closed = True


class PollingLockTests(unittest.TestCase):
    def test_postgres_lock_is_acquired_and_released(self):
        engine = Mock()
        engine.dialect.name = "postgresql"
        connection = FakeConnection([True, True])
        engine.connect.return_value = connection

        lock = acquire_polling_lock(engine, 74201926001, wait_seconds=0)
        self.assertIs(lock, connection)
        self.assertEqual(connection.commits, 1)

        release_polling_lock(lock, 74201926001)
        self.assertEqual(connection.commits, 2)
        self.assertTrue(connection.closed)

    def test_busy_lock_times_out_and_closes_connection(self):
        engine = Mock()
        engine.dialect.name = "postgresql"
        connection = FakeConnection([False])
        engine.connect.return_value = connection

        with self.assertRaises(TimeoutError):
            acquire_polling_lock(engine, 74201926001, wait_seconds=0)
        self.assertTrue(connection.closed)

    def test_non_postgres_development_skips_advisory_lock(self):
        engine = Mock()
        engine.dialect.name = "sqlite"
        self.assertIsNone(acquire_polling_lock(engine, 74201926001))
        engine.connect.assert_not_called()


if __name__ == "__main__":
    unittest.main()
