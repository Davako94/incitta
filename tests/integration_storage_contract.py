"""Opt-in HTTP contract checks against a disposable local Supabase Storage.

Requires fixture paths from a local test database: pending path belongs to the
owner token; approved path references an approved non-demo report. Never point
this script at production. It does not upload or delete fixture data.
"""
import os
import urllib.error
import urllib.parse
import urllib.request
import unittest


class StorageContractIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = os.getenv("SUPABASE_URL", "").rstrip("/")
        cls.anon = os.getenv("SUPABASE_ANON_KEY", "")
        cls.owner = os.getenv("INCITTA_STORAGE_OWNER_JWT", "")
        cls.other = os.getenv("INCITTA_STORAGE_OTHER_JWT", "")
        cls.pending = os.getenv("INCITTA_STORAGE_PENDING_PATH", "")
        cls.approved = os.getenv("INCITTA_STORAGE_APPROVED_PATH", "")
        if os.getenv("INCITTA_ALLOW_LOCAL_STORAGE_TEST") != "yes":
            raise unittest.SkipTest("set explicit opt-in for disposable local Storage")
        if not (cls.base and cls.anon and cls.owner and cls.other and cls.pending and cls.approved):
            raise unittest.SkipTest("local Supabase URL, test tokens and pending/approved fixture paths required")
        if cls.base not in ("http://127.0.0.1:54321", "http://localhost:54321"):
            raise unittest.SkipTest("storage integration checks are restricted to local Supabase")

    def request(self, method, token, path, data=None, extra=None):
        quoted = urllib.parse.quote(path, safe="/")
        req = urllib.request.Request(
            f"{self.base}/storage/v1/object/authenticated/report-images/{quoted}",
            data=data,
            headers={"apikey": self.anon, "Authorization": f"Bearer {token}", **(extra or {})},
            method=method,
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                return response.status
        except urllib.error.HTTPError as exc:
            return exc.code

    def test_attachment_read_and_immutability_policy(self):
        self.assertIn(self.request("GET", self.anon, self.pending), (400, 401, 403, 404))
        self.assertIn(self.request("GET", self.other, self.pending), (400, 401, 403, 404))
        self.assertEqual(self.request("GET", self.owner, self.pending), 200)
        self.assertEqual(self.request("GET", self.anon, self.approved), 200)
        # These are deliberately not executed against production. They assert
        # the API refuses writes against a real confirmed test fixture.
        self.assertIn(self.request("PUT", self.owner, self.approved, b"test", {"Content-Type": "image/jpeg", "x-upsert": "true"}), (400, 401, 403))
        self.assertIn(self.request("DELETE", self.owner, self.approved), (400, 401, 403))


if __name__ == "__main__":
    unittest.main()
