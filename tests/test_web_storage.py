import tempfile
import unittest
from pathlib import Path

from backend.application.service import SecretSantaService
from backend.domain.models import User
from backend.repositories.database import Database
from backend.repositories.repositories import DuplicateGroupName
from backend.repositories.repositories_sqlalchemy import SqlAlchemySessionRepository, SqlAlchemyWebAccessRepository


class SQLiteStorageTests(unittest.TestCase):
    def test_group_names_are_unique_case_insensitively(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Database(str(Path(directory) / "app.sqlite3"))
            database.create_tables()
            store = SqlAlchemyWebAccessRepository(database)
            store.create_web_group("Friends")
            with self.assertRaises(DuplicateGroupName):
                store.create_web_group(" friends ")

    def test_web_group_access_and_session_persist(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Database(str(Path(directory) / "data" / "app.sqlite3"))
            database.create_tables()
            store = SqlAlchemySessionRepository(database)
            access_store = SqlAlchemyWebAccessRepository(database)
            access = access_store.create_web_group("Friends")
            service = SecretSantaService(store)
            service.join(access.group_id, User(1, first_name="Alice", custom_messages={"get_secret_santa": "Keep it secret"}), "Friends")
            service.join(access.group_id, User(2, first_name="Bob"), "Friends")
            created = service.start(access.group_id, "Friends")
            reloaded = SqlAlchemySessionRepository(database).load(access.group_id)
            self.assertTrue(created.started)
            self.assertEqual(created.circle.assignment_map, reloaded.circle.assignment_map)
            self.assertEqual("Keep it secret", reloaded.participants[0].custom_messages["get_secret_santa"])
            self.assertEqual(created.history[0].circle_hash, reloaded.history[0].circle_hash)
            self.assertTrue(access_store.verify_group_token(access.group_id, access.invite_token, "invite"))
            self.assertTrue(access_store.verify_group_token(access.group_id, access.admin_token, "admin"))

    def test_participant_token_is_scoped_to_user_and_group(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Database(str(Path(directory) / "app.sqlite3"))
            database.create_tables()
            store = SqlAlchemyWebAccessRepository(database)
            access = store.create_web_group("Friends")
            token = store.create_participant_token(access.group_id, 42)
            self.assertTrue(store.verify_participant_token(access.group_id, 42, token))
            self.assertFalse(store.verify_participant_token(access.group_id, 43, token))

    def test_blocked_circle_survives_normalized_storage(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Database(str(Path(directory) / "app.sqlite3"))
            database.create_tables()
            sessions = SqlAlchemySessionRepository(database)
            access = SqlAlchemyWebAccessRepository(database).create_web_group("Friends")
            service = SecretSantaService(sessions)
            users = [User(1, first_name="Alice"), User(2, first_name="Bob"), User(3, first_name="Cara")]
            for user in users:
                service.join(access.group_id, user, "Friends")
            service.block_circle(access.group_id, users, "Friends")
            reloaded = sessions.load(access.group_id)
            self.assertEqual([1, 2, 3], list(reloaded.history[0].participant_ids))


if __name__ == "__main__":
    unittest.main()
