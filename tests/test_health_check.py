import io
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from health_check import check_public_catalog, main


class FakeResponse:
    status = 200

    def __init__(self, html):
        self.html = html

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, limit):
        return self.html[:limit].encode("utf-8")


class PublicHealthTest(unittest.TestCase):
    def run_local_monitor(self, overrides=None):
        base = "https://slash-agent.vercel.app/"
        pages = {
            base: (ROOT / "index.html").read_text(encoding="utf-8"),
            base + "catalog.html": (ROOT / "catalog.html").read_text(encoding="utf-8"),
            base + "privacy.html": (ROOT / "privacy.html").read_text(encoding="utf-8"),
        }
        pages.update(overrides or {})
        with (
            patch("health_check.urlopen", side_effect=lambda req, timeout: FakeResponse(pages[req.full_url])) as fetch,
            patch.dict("os.environ", {"OBNOTE_SUPABASE_PUBLIC_KEY": "sb_publishable_test", "GITHUB_STEP_SUMMARY": ""}),
            patch("health_check.fetch_json", return_value=[]) as api,
            redirect_stdout(io.StringIO()),
            redirect_stderr(io.StringIO()) as errors,
        ):
            status = main()
        self.assertCountEqual((call.args[0].full_url for call in fetch.call_args_list), pages)
        api.assert_called_once()
        return status, errors.getvalue()

    def test_monitor_accepts_current_pages(self):
        self.assertEqual(self.run_local_monitor(), (0, ""))

    def test_homepage_placeholder_fails(self):
        status, errors = self.run_local_monitor({"https://slash-agent.vercel.app/": "<h1>SLASH</h1>"})
        self.assertEqual(status, 1)
        self.assertIn("FAIL: Branded homepage", errors)

    def test_homepage_served_at_catalog_route_fails(self):
        status, errors = self.run_local_monitor({
            "https://slash-agent.vercel.app/catalog.html": (ROOT / "index.html").read_text(encoding="utf-8"),
        })
        self.assertEqual(status, 1)
        self.assertIn("FAIL: Product catalog", errors)

    def test_public_products_no_writes(self):
        with patch("health_check.fetch_json", return_value=[{"code": "1001"}]) as fetch:
            self.assertEqual(check_public_catalog("sb_publishable_test"), 1)
        self.assertEqual(fetch.call_count, 1)
        self.assertIn("published=eq.true", fetch.call_args.args[0].full_url)

    def test_secret_key_not_accepted_in_public_monitor(self):
        with self.assertRaisesRegex(ValueError, "public read-only"):
            check_public_catalog("sb_secret_test")


if __name__ == "__main__":
    unittest.main()
