import unittest
from uuid import uuid4

from app import app


class CatalogApiTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_health(self):
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"status": "ok"})

    def test_create_search_and_filter_books(self):
        tag = uuid4().hex[:8]
        first = {
            "title": f"Python {tag}",
            "author": f"Author {tag}",
            "category": f"Programming {tag}",
            "publication_year": 2024,
        }
        second = {
            "title": f"Linux {tag}",
            "author": first["author"],
            "category": f"Systems {tag}",
            "publication_year": 2023,
        }

        created = self.client.post("/books", json=first)
        self.assertEqual(created.status_code, 201)
        book = created.get_json()
        self.assertEqual({key: book[key] for key in first}, first)
        self.assertEqual(self.client.post("/books", json=second).status_code, 201)

        search = self.client.get("/books", query_string={"q": tag.upper()})
        self.assertEqual(search.status_code, 200)
        self.assertCountEqual(
            [item["title"] for item in search.get_json()],
            [first["title"], second["title"]],
        )

        filtered = self.client.get(
            "/books",
            query_string={
                "q": tag,
                "author": first["author"],
                "category": first["category"],
            },
        )
        self.assertEqual(filtered.status_code, 200)
        self.assertEqual(filtered.get_json(), [book])

    def test_rejects_invalid_year(self):
        response = self.client.post(
            "/books",
            json={
                "title": "Invalid book",
                "author": "Example author",
                "category": "Example category",
                "publication_year": 0,
            },
        )

        self.assertEqual(response.status_code, 400)
