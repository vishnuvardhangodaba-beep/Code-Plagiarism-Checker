import io
import tempfile
import unittest
from pathlib import Path

from analyzer import compare_many, compare_sources
from app import app, report_serializer
from database import Database
from report_generator import generate_csv, generate_pdf
from tokenizer import detect_language


class AnalyzerTests(unittest.TestCase):
    def test_identical_code(self):
        code = "def total(values):\n    return sum(values)\n"
        self.assertEqual(compare_sources("a.py", code, "b.py", code)["similarity"], 100)

    def test_different_code(self):
        left = "def add(a, b):\n    return a + b\n"
        right = "class Bird:\n    def fly(self):\n        print('sky')\n"
        self.assertLess(compare_sources("a.py", left, "b.py", right)["similarity"], 25)

    def test_partial_copy_reports_lines(self):
        left = "def process(items):\n    clean = []\n    for item in items:\n        clean.append(item.strip())\n    return clean\n"
        right = "def other(data):\n    for entry in data:\n        print(entry)\n    clean = []\n    for item in data:\n        clean.append(item.strip())\n    return clean\n"
        result = compare_sources("a.py", left, "b.py", right)
        self.assertGreater(result["similarity"], 0)
        self.assertTrue(result["matches"])
        self.assertGreaterEqual(result["matches"][0]["line1_start"], 1)

    def test_renamed_variables_and_formatting(self):
        left = "def sum_values(numbers):\n    total = 0\n    for number in numbers:\n        total += number\n    return total\n"
        right = "def add_items(items):\n\n    result=0\n    for item in items: result+=item\n    return result\n"
        self.assertEqual(compare_sources("a.py", left, "b.py", right)["similarity"], 100)

    def test_empty_input(self):
        result = compare_sources("a.py", "", "b.py", "print('hi')\n")
        self.assertEqual(result["similarity"], 0)
        self.assertFalse(result["matches"])

    def test_language_detection_and_cross_language_error(self):
        self.assertEqual(detect_language("Hello.JAVA"), "java")
        with self.assertRaisesRegex(ValueError, "same language"):
            compare_sources("a.py", "x=1", "b.java", "int x=1;")

    def test_supported_languages_tokenize_and_compare(self):
        examples = {
            "py": "def add(value):\n    return value + 1\n",
            "java": "class Demo { int add(int value) { return value + 1; } }",
            "c": "int add(int value) { return value + 1; }",
            "cpp": "#include <iostream>\nint add(int value) { return value + 1; }",
            "js": "function add(value) { return value + 1; }",
        }
        for extension, code in examples.items():
            with self.subTest(extension=extension):
                result = compare_sources(f"first.{extension}", code, f"second.{extension}", code)
                self.assertEqual(result["similarity"], 100)

    def test_multiple_files_pairwise(self):
        files = [("a.py", "x = 1\n"), ("b.py", "x = 1\n"), ("c.py", "y = 2\n")]
        self.assertEqual(len(compare_many(files)), 3)


class WebTests(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True)
        self.client = app.test_client()

    @staticmethod
    def upload_file(name, content):
        return (io.BytesIO(content.encode("utf-8")), name)

    def test_home_and_upload_compare(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        response = self.client.post("/check", data={"files": [
            self.upload_file("one.py", "def f(a):\n return a+1\n"),
            self.upload_file("two.py", "def g(x):\n return x + 1\n")
        ]}, content_type="multipart/form-data")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Similarity", response.data)
        self.assertIn(b"lines", response.data)

    def test_missing_uploads_and_unsupported_type(self):
        response = self.client.post("/check", data={})
        self.assertEqual(response.status_code, 302)
        response = self.client.post("/check", data={"files": [
            self.upload_file("one.py", "x=1"), self.upload_file("bad.txt", "x=1")
        ]}, content_type="multipart/form-data")
        self.assertEqual(response.status_code, 302)
        self.assertIn("Unsupported", self.client.get(response.location).get_data(as_text=True))

    def test_file_size_limit(self):
        response = self.client.post("/check", data={"files": [
            self.upload_file("one.py", "x" * (1024 * 1024 + 1)), self.upload_file("two.py", "x=1")
        ]}, content_type="multipart/form-data")
        self.assertEqual(response.status_code, 302)

    def test_csv_and_pdf_downloads(self):
        data = [{"file1": "one.py", "file2": "two.py", "language": "python",
                 "similarity": 80.0, "summary": "Matched", "methods": ["Rabin-Karp"],
                 "matches": [{"line1_start": 2, "line1_end": 3, "line2_start": 4,
                              "line2_end": 5, "code1": "return x", "code2": "return y"}]}]
        token = report_serializer.dumps({"results": data, "analysis_date": "2026-12-07 12:00 UTC"})
        for kind, mime, signature in (("csv", "text/csv", b"File 1"), ("pdf", "application/pdf", b"%PDF-1.4")):
            response = self.client.post(f"/report/{kind}", data={"report_token": token})
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.mimetype.startswith(mime.split("/")[0]))
            self.assertTrue(response.data.startswith(signature) if kind == "pdf" else signature in response.data)

    def test_invalid_report_payload(self):
        self.assertEqual(self.client.post("/report/pdf", data={"report_token": "tampered"}).status_code, 400)
        self.assertEqual(self.client.post("/report/unknown", data={}).status_code, 404)


class ReportAndDatabaseTests(unittest.TestCase):
    def test_report_generators(self):
        result = {"file1": "a.py", "file2": "b.py", "language": "python", "similarity": 50,
                  "summary": "Half", "methods": ["Rabin-Karp"], "matches": []}
        self.assertIn(b"a.py", generate_csv([result], "today"))
        self.assertIn(b"%PDF", generate_pdf([result], "today"))

    def test_database_migrates_legacy_shape_and_saves_metadata_only(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "reports.db")
            import sqlite3
            connection = sqlite3.connect(path)
            try:
                connection.execute("CREATE TABLE reports(id INTEGER PRIMARY KEY, similarity REAL, details TEXT)")
                connection.commit()
            finally:
                connection.close()
            db = Database(path)
            db.initialize()
            identifier = db.save_report({"file1": "a.py", "file2": "b.py", "language": "python",
                "similarity": 42.0, "methods": ["Rabin-Karp"], "summary": "A match",
                "matches": [{"code1": "SECRET SOURCE"}]})
            self.assertEqual(identifier, 1)
            rows = db.list_reports()
            self.assertEqual(rows[0]["file1"], "a.py")
            self.assertNotIn("SECRET SOURCE", rows[0]["details"])


if __name__ == "__main__":
    unittest.main()
