import json
import random
import tempfile
import unittest
from pathlib import Path

from backend.application.service import SecretSantaService
from backend.domain.models import Circle, Group, Session, User, create_new_circle
from backend.repositories.storage import JsonSessionStore


USERS = [User(i, f"user{i}", f"User {i}") for i in range(1, 5)]


class CircleTests(unittest.TestCase):
    def test_hash_is_the_same_for_rotations(self):
        circles = [Circle(tuple(USERS[index:] + USERS[:index])) for index in range(4)]
        self.assertEqual(len({circle.hash for circle in circles}), 1)

    def test_new_circle_avoids_previous_hash(self):
        first = create_new_circle(USERS, set(), random.Random(1))
        second = create_new_circle(USERS, {first.hash}, random.Random(2))
        self.assertNotEqual(first.hash, second.hash)


class PersistenceTests(unittest.TestCase):
    def test_missing_store_file_is_created(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "nested" / "assignments.json"
            JsonSessionStore(str(path))
            self.assertTrue(path.exists())
            self.assertEqual(json.loads(path.read_text())["sessions"], {})

    def test_session_survives_reload_and_debug_circle_is_optional(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "assignments.json"
            service = SecretSantaService(JsonSessionStore(str(path), show_circle=True))
            session = service.join(42, USERS[0], "Test group")
            for user in USERS[1:]:
                session = service.join(42, user, "Test group")
            created = service.start(42, "Test group")
            reloaded = SecretSantaService(JsonSessionStore(str(path), show_circle=True)).get_session(42)
            self.assertEqual(created.circle.assignment_map, reloaded.circle.assignment_map)
            saved = json.loads(path.read_text())["sessions"]["42"]
            self.assertIn("showCircle", saved)
            self.assertEqual(saved["status"], "active")

    def test_new_session_avoids_the_previous_circle(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "assignments.json"
            service = SecretSantaService(JsonSessionStore(str(path)))
            for user in USERS:
                service.join(42, user)
            first = service.start(42)
            second = service.start_new(42)
            self.assertNotEqual(first.circle.hash, second.circle.hash)
            self.assertEqual(len(second.history), 2)

    def test_historical_circle_can_be_blocked_before_first_draw(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "assignments.json"
            service = SecretSantaService(JsonSessionStore(str(path)))
            for user in USERS:
                service.join(42, user)
            historical = [USERS[2], USERS[0], USERS[1], USERS[3]]
            service.block_circle(42, historical)
            service.block_circle(42, historical)
            session = service.get_session(42)
            self.assertEqual(session.history[0].users, tuple(historical))
            self.assertNotEqual(service.start(42).circle.hash, Circle(tuple(historical)).hash)

    def test_blocked_circle_requires_each_participant_exactly_once(self):
        session = Session(Group(42), participants=list(USERS))
        with self.assertRaises(ValueError):
            session.block_circle([USERS[0], USERS[1], USERS[2], USERS[2]])

    def test_blocked_pair_is_forbidden_in_both_directions(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "assignments.json"
            service = SecretSantaService(JsonSessionStore(str(path)))
            for user in USERS:
                service.join(42, user)
            service.block_pair(42, USERS[0], USERS[1])
            session = service.start(42)
            assignments = session.circle.assignment_map
            self.assertNotEqual(assignments[USERS[0].id], USERS[1].id)
            self.assertNotEqual(assignments[USERS[1].id], USERS[0].id)
            reloaded = service.get_session(42)
            self.assertEqual(len(reloaded.blocked_pairs), 1)

    def test_custom_user_message_is_persisted(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "assignments.json"
            user = User(1, "stoezz", "Stoezz", custom_messages={"get_secret_santa": "Niente putti quest anno"})
            service = SecretSantaService(JsonSessionStore(str(path)))
            service.join(42, user)
            loaded = service.get_session(42).participants[0]
            self.assertEqual(loaded.additional_text("get_secret_santa"), "Niente putti quest anno")

    def test_user_can_have_multiple_active_group_sessions(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "assignments.json"
            service = SecretSantaService(JsonSessionStore(str(path)))
            for chat_id in (42, 84):
                for user in USERS:
                    service.join(chat_id, user, f"Group {chat_id}")
                service.start(chat_id)
            sessions = service.get_sessions_for_user(USERS[0].id)
            self.assertEqual({session.chat_id for session in sessions}, {42, 84})

    def test_join_after_start_is_rejected(self):
        session = Session(Group(42))
        session.participants.extend(USERS)
        session.start(random.Random(1))
        with self.assertRaises(RuntimeError):
            session.join(User(99, "late"))


if __name__ == "__main__":
    unittest.main()
