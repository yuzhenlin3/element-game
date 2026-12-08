import unittest
try:
    import app as flask_app
except ModuleNotFoundError as exc:
    if exc.name == 'flask':
        raise unittest.SkipTest('Flask 尚未安裝；請先依 requirements.txt 安裝依賴。')
    raise

class ApiTests(unittest.TestCase):
    def setUp(self):
        flask_app.app.config["TESTING"] = True
        flask_app.games.clear()
        self.client = flask_app.app.test_client()

    def test_health_and_create_game(self):
        self.assertEqual(self.client.get("/api/health").status_code, 200)
        response = self.client.post("/api/new", json={"player_count": 3, "names": ["甲", "乙", "丙"], "seed": 7})
        self.assertEqual(response.status_code, 201)
        data = response.get_json()
        self.assertTrue(data["ok"])
        self.assertEqual(len(data["game"]["players"]), 3)
        self.assertEqual([p["hand_count"] for p in data["game"]["players"]], [3, 3, 3])

    def test_reject_invalid_player_count(self):
        response = self.client.post("/api/new", json={"player_count": 2})
        self.assertEqual(response.status_code, 400)

if __name__ == "__main__":
    unittest.main()
