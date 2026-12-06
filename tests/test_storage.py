import pickle
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from chat_storage import storage_service as ss


class StorageTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "test.db"
        self.patches = [
            mock.patch.object(ss, "DB_FILE", self.db),
            mock.patch.object(ss, "PBKDF2_ITERATIONS", 1_000),  # fast; default is asserted separately
        ]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()


class AuthTests(StorageTestCase):
    def test_default_iterations_are_strong(self):
        self.patches[1].stop()
        try:
            self.assertGreaterEqual(ss.PBKDF2_ITERATIONS, 600_000)
        finally:
            self.patches[1].start()

    def test_register_login_and_generic_errors(self):
        ok, uid = ss.register_user("A@Example.com", "password123")
        self.assertTrue(ok)
        self.assertEqual(len(uid), 24)
        ok, res = ss.authenticate_user("a@example.com", "password123")
        self.assertTrue(ok)
        self.assertEqual(res["user_id"], uid)
        self.assertEqual(ss.authenticate_user("a@example.com", "wrong")[1], "Invalid email or password.")
        self.assertEqual(ss.authenticate_user("nobody@example.com", "x")[1], "Invalid email or password.")

    def test_validation(self):
        self.assertFalse(ss.register_user("not-an-email", "password123")[0])
        self.assertFalse(ss.register_user("a@b.co", "short")[0])
        self.assertTrue(ss.register_user("a@b.co", "password123")[0])
        self.assertFalse(ss.register_user("a@b.co", "password123")[0])

    def test_lockout_after_repeated_failures(self):
        ss.register_user("lock@example.com", "password123")
        for _ in range(ss.MAX_FAILED_LOGINS):
            ss.authenticate_user("lock@example.com", "bad")
        ok, msg = ss.authenticate_user("lock@example.com", "password123")
        self.assertFalse(ok)
        self.assertIn("Too many", msg)

    def test_legacy_hash_is_accepted_and_upgraded(self):
        import hashlib, os

        salt = os.urandom(16)
        legacy = f"{salt.hex()}:{hashlib.pbkdf2_hmac('sha256', b'oldpass12', salt, ss.LEGACY_ITERATIONS).hex()}"
        conn = ss._connect()
        conn.execute("INSERT INTO users VALUES ('u1','old@example.com',?,0)", (legacy,))
        conn.commit(); conn.close()
        with mock.patch.object(ss, "PBKDF2_ITERATIONS", ss.LEGACY_ITERATIONS + 1):
            ok, _ = ss.authenticate_user("old@example.com", "oldpass12")
            self.assertTrue(ok)
            conn = ss._connect()
            stored = conn.execute("SELECT password_hash FROM users WHERE user_id='u1'").fetchone()[0]
            conn.close()
            self.assertTrue(stored.startswith("pbkdf2_sha256$"))
            self.assertTrue(ss.authenticate_user("old@example.com", "oldpass12")[0])


class HistoryTests(StorageTestCase):
    def _data(self):
        threads = ["t1", "t2"]
        titles = {"t1": "One", "t2": "Two"}
        hist = {
            "t1": [{"role": "user", "content": "hi", "attachments": [{"name": "a.png", "bytes": b"\x00\x01"}]}],
            "t2": [{"role": "assistant", "content": "yo", "files": [{"name": "f", "bytes": b"\xff"}]}],
        }
        return threads, titles, hist

    def test_roundtrip_with_bytes(self):
        t, ti, h = self._data()
        ss.save_history(t, ti, h, "u1")
        lt, lti, lh = ss.load_history("u1")
        self.assertEqual(lt, ["t1", "t2"])
        self.assertEqual(lti["t2"], "Two")
        self.assertEqual(lh["t1"][0]["attachments"][0]["bytes"], b"\x00\x01")

    def test_only_thread_does_not_rewrite_others(self):
        t, ti, h = self._data()
        ss.save_history(t, ti, h, "u1")
        h["t1"].append({"role": "user", "content": "new"})
        h["t2"].append({"role": "user", "content": "should not be saved"})
        ss.save_history(t, ti, h, "u1", only_thread="t1")
        _, _, lh = ss.load_history("u1")
        self.assertEqual(len(lh["t1"]), 2)
        self.assertEqual(len(lh["t2"]), 1)

    def test_users_are_isolated_and_cannot_overwrite(self):
        t, ti, h = self._data()
        ss.save_history(t, ti, h, "u1")
        self.assertEqual(ss.load_history("u2"), ([], {}, {}))
        evil = {"t1": [{"role": "user", "content": "pwned"}]}
        ss.save_history(["t1"], {"t1": "Hacked"}, evil, "u2")
        _, titles, lh = ss.load_history("u1")
        self.assertEqual(titles["t1"], "One")
        self.assertEqual(lh["t1"][0]["content"], "hi")

    def test_delete_cascades(self):
        t, ti, h = self._data()
        ss.save_history(t, ti, h, "u1")
        ss.delete_thread_from_disk("t1", t, ti, h, "u1")
        lt, _, lh = ss.load_history("u1")
        self.assertEqual(lt, ["t2"])
        conn = ss._connect()
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM thread_data WHERE thread_id='t1'").fetchone()[0], 0)
        conn.close()

    def test_corrupt_thread_does_not_hide_others(self):
        t, ti, h = self._data()
        ss.save_history(t, ti, h, "u1")
        conn = ss._connect()
        conn.execute("UPDATE thread_data SET messages_json='{not json' WHERE thread_id='t1'")
        conn.commit(); conn.close()
        lt, _, lh = ss.load_history("u1")
        self.assertEqual(lt, ["t1", "t2"])
        self.assertEqual(lh["t1"], [])
        self.assertEqual(lh["t2"][0]["content"], "yo")


class MigrationTests(StorageTestCase):
    def test_pickle_blobs_are_converted(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "migrate", Path(__file__).resolve().parent.parent / "scripts" / "migrate_pickle_history.py"
        )
        migrate_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(migrate_mod)

        conn = sqlite3.connect(str(self.db))
        conn.execute("CREATE TABLE thread_blobs (thread_id TEXT PRIMARY KEY, messages_blob BLOB)")
        ss._ensure_schema(conn)
        conn.execute("INSERT INTO threads VALUES ('t1','u1','One',0,0)")
        conn.execute("INSERT INTO threads VALUES ('bad','u1','Bad',1,0)")
        conn.execute("INSERT INTO thread_blobs VALUES ('t1', ?)", (pickle.dumps([{"role": "user", "content": "old", "b": b"\x01"}]),))
        conn.execute("INSERT INTO thread_blobs VALUES ('bad', ?)", (b"garbage",))
        conn.commit()
        migrated, failed = migrate_mod.migrate(conn)
        self.assertEqual((migrated, failed), (1, 1))
        raw = conn.execute("SELECT messages_json FROM thread_data WHERE thread_id='t1'").fetchone()[0]
        self.assertEqual(ss.loads_messages(raw)[0]["b"], b"\x01")
        conn.close()


if __name__ == "__main__":
    unittest.main()
