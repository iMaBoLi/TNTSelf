import ast
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class RepositoryChecks(unittest.TestCase):
    def test_all_python_files_parse(self):
        files = list((ROOT / "TNTSelf").rglob("*.py")) + [ROOT / "installreqs.py"]
        self.assertGreater(len(files), 20)
        for path in files:
            with self.subTest(path=str(path.relative_to(ROOT))):
                ast.parse(path.read_text(encoding="utf-8"), filename=str(path))

    def test_redis_removed_from_runtime(self):
        paths = [
            ROOT / "TNTSelf" / "config.py",
            ROOT / "TNTSelf" / "functions" / "database.py",
            ROOT / "requirements.txt",
            ROOT / ".env.example",
        ]
        for path in paths:
            with self.subTest(path=str(path.relative_to(ROOT))):
                self.assertNotRegex(path.read_text(encoding="utf-8").lower(), r"redis")

    def test_semantic_version_matches_package(self):
        version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        self.assertRegex(version, r"^\d+\.\d+\.\d+$")
        package = (ROOT / "TNTSelf" / "__init__.py").read_text(encoding="utf-8")
        self.assertIn(f'"{version}"', package)

    def test_railway_requires_postgres(self):
        database = (ROOT / "TNTSelf" / "functions" / "database.py").read_text(encoding="utf-8")
        self.assertIn("DATABASE_URL is required on Railway", database)


if __name__ == "__main__":
    unittest.main()
