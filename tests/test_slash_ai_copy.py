import http.client
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import generate_short_script as generator


PRODUCT = {"code": "P-123", "name": "Desk Stand", "tagline": "Desk-mounted display",
           "description": "A desk accessory", "features": ["Adjustable height"],
           "published": True, "is_demo": False, "purchase_url": "https://seller.invalid",
           "rights_file": "private-license.txt"}
COPY = {"narration": ["Meet the desk stand.", "Raise the display.",
                      "Adjust the height.", "Explore the details."],
        "title": "A closer look at Desk Stand", "description": "Explore adjustable height."}


def envelope(copy):
    return json.dumps({"status": "completed", "output": [{"type": "message", "role": "assistant",
                       "status": "completed", "content": [{"type": "output_text",
                       "text": json.dumps(copy)}]}]}).encode()


class CopyCliTest(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory(dir=Path.cwd())))
        self.enterContext(patch.dict(os.environ, {"SLASH_OPENAI_API_KEY": "fixture-key",
                               "OBNOTE_SUPABASE_PUBLIC_KEY": "sb_publishable_fixture"}, clear=True))
        self.catalog = self.enterContext(patch.object(generator, "fetch_json", return_value=[PRODUCT]))
        self.connect = self.enterContext(patch.object(http.client, "HTTPSConnection"))
        self.conn = self.connect.return_value
        self.response = self.conn.getresponse.return_value
        self.response.status = 200
        self.response.read.side_effect = io.BytesIO(envelope(COPY)).read

    def run_cli(self, *options):
        with patch.object(sys, "argv", ["generate_short_script", "--code", "P-123",
                                        "--outdir", str(self.folder), *options]):
            generator.main()

    def test_default_stays_offline_for_copy(self):
        self.run_cli()
        self.connect.assert_not_called()
        self.assertEqual({p.name for p in self.folder.iterdir()}, {"obnote-P-123-" + suffix for
                         suffix in ("script.json", "captions.srt", "youtube-title.txt",
                                    "youtube-description.txt")})

    def test_paid_request_and_review_file_are_isolated(self):
        self.run_cli()
        before = {p: p.read_bytes() for p in self.folder.iterdir()}
        self.run_cli("--copy-provider", "openai")
        self.assertEqual(before, {p: p.read_bytes() for p in before})
        review, = set(self.folder.iterdir()) - before.keys()
        self.assertEqual(review.name, "obnote-P-123-openai-review.json")
        draft = json.loads(review.read_text())
        self.assertTrue(draft["requires_human_review"])
        self.assertEqual(draft["model"], "gpt-4o-mini")
        self.assertEqual(draft["narration"], COPY["narration"] + ["Search SLASH for product code P-123."])
        self.assertEqual(draft["youtube_title"], COPY["title"])
        self.assertIn(COPY["description"], draft["youtube_description"])
        self.assertIn(generator.youtube_metadata(PRODUCT)[1], draft["youtube_description"])
        self.assertEqual(draft["disclosure"], generator.storyboard(PRODUCT)["disclosure"])
        query = parse_qs(urlsplit(self.catalog.call_args.args[0].full_url).query)
        self.assertEqual(query["published"], ["eq.true"])
        self.assertEqual(self.connect.call_args.args, ("api.openai.com",))
        self.assertTrue(0 < self.connect.call_args.kwargs["timeout"] <= 30)
        method, path = self.conn.request.call_args.args
        self.assertEqual((method, path), ("POST", "/v1/responses"))
        kwargs = self.conn.request.call_args.kwargs
        self.assertEqual(kwargs["headers"]["Authorization"], "Bearer fixture-key")
        body = json.loads(kwargs["body"])
        self.assertEqual(body["model"], "gpt-4o-mini")
        self.assertIs(body["store"], False)
        self.assertFalse(body.get("tools"))
        self.assertTrue(0 < body["max_output_tokens"] <= 600)
        fmt = body["text"]["format"]
        self.assertEqual(fmt["type"], "json_schema")
        self.assertIs(fmt["strict"], True)
        self.assertIs(fmt["schema"]["additionalProperties"], False)
        self.assertEqual(json.loads(body["input"]), {k: PRODUCT[k] for k in
                                                    ("name", "tagline", "description", "features")})
        for value in ("P-123", PRODUCT["purchase_url"], PRODUCT["rights_file"]):
            self.assertNotIn(value, str(body))

    def rejected(self):
        with self.assertRaises(SystemExit) as error:
            self.run_cli("--copy-provider", "openai")
        self.assertIsInstance(error.exception.code, str)
        self.assertNotIn("sensitive-detail", error.exception.code)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_only_explicitly_published_non_demo_products(self):
        for field, value in (("published", False), ("published", None),
                             ("is_demo", True), ("is_demo", None)):
            with self.subTest(field=field, value=value):
                self.catalog.return_value = [dict(PRODUCT, **{field: value})]
                self.rejected()
        self.connect.assert_not_called()

    def test_rejects_links_secrets_and_oversize_input_before_request(self):
        for changes in ({"name": "www.shop.example"}, {"description": "Visit example.com/p"},
                        {"tagline": "Bearer sensitive-detail"}, {"features": ["sk-proj-sensitive-detail"]},
                        {"description": '{"token": "sensitive-detail"}'},
                        {"description": "x" * 5000}, {"features": ["x"] * 100}):
            with self.subTest(changes=list(changes)):
                self.catalog.return_value = [dict(PRODUCT, **changes)]
                self.rejected()
        self.connect.assert_not_called()

    def test_shared_key_alone_cannot_authorize_call(self):
        del os.environ["SLASH_OPENAI_API_KEY"]
        os.environ["OPENAI_API_KEY"] = "sensitive-detail"
        self.rejected()
        self.connect.assert_not_called()

    def test_redirect_rate_limit_and_timeout_never_retry(self):
        for status in (307, 429, 500, None):
            with self.subTest(status=status):
                self.conn.reset_mock()
                self.response.status = status
                if status is None:
                    self.conn.getresponse.side_effect = TimeoutError("sensitive-detail")
                self.rejected()
                self.assertEqual(self.conn.request.call_count, 1)
                self.response.read.assert_not_called()

    def test_invalid_or_incomplete_response_creates_no_draft(self):
        for data in (b"sensitive-detail", b"x" * 100_000,
                     envelope(COPY).replace(b'"completed"', b'"incomplete"', 1),
                     envelope(dict(COPY, title="https://sensitive-detail.invalid")),
                     envelope(dict(COPY, narration=["a"])), envelope(dict(COPY, extra="sensitive-detail"))):
            with self.subTest(size=len(data)):
                self.response.read.side_effect = io.BytesIO(data).read
                self.rejected()
                limit, = self.response.read.call_args.args
                self.assertTrue(0 < limit < 100_000)
