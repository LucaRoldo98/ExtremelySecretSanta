import tempfile
import unittest
from pathlib import Path

from domain import User
from service import SecretSantaService
from web_storage import SQLiteStore


class SQLiteStorageTests(unittest.TestCase):
    def test_web_group_access_and_session_persist(self):
        with tempfile.TemporaryDirectory() as directory:
            store = SQLiteStore(str(Path(directory) / "data" / "app.sqlite3"))
            access = store.create_web_group("Friends")
            service = SecretSantaService(store)
            service.join(access.group_id, User(1, first_name="Alice"), "Friends")
            service.join(access.group_id, User(2, first_name="Bob"), "Friends")
            created = service.start(access.group_id, "Friends")
            reloaded = SQLiteStore(str(Path(directory) / "data" / "app.sqlite3")).load(access.group_id)
            self.assertTrue(created.started)
            self.assertEqual(created.circle.assignment_map, reloaded.circle.assignment_map)
            self.assertTrue(store.verify_group_token(access.group_id, access.invite_token, "invite"))
            self.assertTrue(store.verify_group_token(access.group_id, access.admin_token, "admin"))

    def test_participant_token_is_scoped_to_user_and_group(self):
        with tempfile.TemporaryDirectory() as directory:
            store = SQLiteStore(str(Path(directory) / "app.sqlite3"))
            access = store.create_web_group("Friends")
            token = store.create_participant_token(access.group_id, 42)
            self.assertTrue(store.verify_participant_token(access.group_id, 42, token))
            self.assertFalse(store.verify_participant_token(access.group_id, 43, token))


if __name__ == "__main__":
    unittest.main()
