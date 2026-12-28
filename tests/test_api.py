"""End-to-end API tests against the real search engine and movie data.

Run from the project root with: python -m unittest -v
"""

import unittest

from fastapi.testclient import TestClient

from backend.main import app

INTERSTELLAR = 157336
BATMAN_1966 = 2661
BATMAN_1989 = 268


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.client.__enter__()
        cls.addClassCleanup(cls.client.__exit__, None, None, None)

    def test_movie_route_returns_the_requested_movie(self):
        response = self.client.get(f"/movie/{INTERSTELLAR}")
        self.assertEqual(response.status_code, 200)
        movie = response.json()
        self.assertEqual(movie["id"], INTERSTELLAR)
        self.assertEqual(movie["title"], "Interstellar")
        self.assertEqual(movie["release_date"], "2014-11-05")
        self.assertIn("Science Fiction", movie["genres"])

    def test_movie_route_tells_same_titled_movies_apart(self):
        old = self.client.get(f"/movie/{BATMAN_1966}").json()
        new = self.client.get(f"/movie/{BATMAN_1989}").json()
        self.assertEqual(old.get("release_date"), "1966-07-30")
        self.assertEqual(new.get("release_date"), "1989-06-23")
        self.assertNotEqual(old["overview"], new["overview"])

    def test_movie_route_has_no_scores_without_a_query(self):
        movie = self.client.get(f"/movie/{INTERSTELLAR}").json()
        self.assertIn("final_score", movie)
        self.assertIsNone(movie["final_score"])

    def test_movie_route_includes_scores_for_the_originating_query(self):
        query = "space exploration"
        results = self.client.get("/search", params={"q": query}).json()["results"]
        expected = results[0]
        movie = self.client.get(f"/movie/{expected['id']}", params={"q": query}).json()
        self.assertEqual(movie, expected)

    def test_unknown_movie_is_404(self):
        response = self.client.get("/movie/999999999")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"], "Movie not found")

    def test_search_results_have_unique_ids(self):
        results = self.client.get("/search", params={"q": "Batman"}).json()["results"]
        ids = [movie["id"] for movie in results]
        self.assertIn(BATMAN_1966, ids)
        self.assertIn(BATMAN_1989, ids)
        self.assertEqual(len(ids), len(set(ids)))

    def test_hyphenated_query_is_expanded(self):
        expanded = app.state.search_engine._expand_query("Mind-Bending Sci-Fi")
        self.assertIn("dream layers", expanded)
        self.assertIn("futuristic technology", expanded)

    def test_ai_query_is_expanded(self):
        expanded = app.state.search_engine._expand_query("AI Movies")
        self.assertIn("artificial intelligence", expanded)

    def test_ai_inside_another_word_is_not_expanded(self):
        expanded = app.state.search_engine._expand_query("a painter in Spain")
        self.assertEqual(expanded, "a painter in Spain")

    def test_ai_query_scores_matching_keywords(self):
        results = self.client.get("/search", params={"q": "AI Movies"}).json()["results"]
        self.assertTrue(any(movie["keyword_score"] > 0 for movie in results))

    def test_health_is_ok_once_the_engine_is_loaded(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_content_score_belongs_to_the_right_movie(self):
        engine = app.state.search_engine
        ids = engine.store.metadata["movieId"].tolist()
        rows = [ids.index(BATMAN_1966), ids.index(INTERSTELLAR)]
        self.assertEqual(engine._score_content("adamwest", rows), [1.0, 0.0])


if __name__ == "__main__":
    unittest.main()
