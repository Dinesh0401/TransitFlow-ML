import json
import unittest
from transitflow.transitland_probe import probe,SHA,FEED
def meta():
    return json.dumps({"feed_versions":[{"sha1":SHA,"feed":{"onestop_id":FEED}}]}).encode()
class TransitlandTests(unittest.TestCase):
    def test_entitlement_denied_not_success(self):
        r=probe("fixture",lambda suffix,key,limit:(403,b"") if suffix.endswith("/download") else (200,meta()))
        self.assertTrue(r["authentication_verified"])
        self.assertFalse(r["historical_download_verified"])
        self.assertEqual(r["download_http_status"],403)
    def test_missing_key(self):
        with self.assertRaises(ValueError):probe("")
    def test_metadata_denied(self):
        r=probe("fixture",lambda *args:(401,b""))
        self.assertFalse(r["authentication_verified"])
    def test_wrong_zip_rejected(self):
        with self.assertRaisesRegex(ValueError,"SHA1 mismatch"):
            probe("fixture",lambda suffix,key,limit:(200,b"not the archive") if suffix.endswith("/download") else (200,meta()))

    def test_archive_redirect_policy(self):
        from transitflow.transitland_probe import archive_redirect
        for url in ("https://transitland.blob.core.windows.net/archive/file?signature=fixture","https://storage.googleapis.com/bucket/file?signature=fixture","https://example.s3.us-east-1.amazonaws.com/archive"):
            self.assertEqual(archive_redirect(url),url)
        for url in ("http://storage.googleapis.com/file","https://storage.googleapis.com.evil.test/x","https://localhost/x","https://other.blob.core.windows.net/x","https://transitland.blob.core.windows.net.evil.test/x","https://user@storage.googleapis.com/x","https://storage.googleapis.com:444/x"):
            with self.assertRaises(ValueError):archive_redirect(url)

    def test_redirect_diagnostic_never_includes_signed_url(self):
        from transitflow.transitland_probe import redirect_diagnostic
        d=redirect_diagnostic("https://archive.example.org/path?signature=secret","fixture","initial")
        self.assertEqual(d,{"redirect_stage":"initial","redirect_host":"archive.example.org"})
        self.assertEqual(redirect_diagnostic("https://fixture.example.org/a","fixture","initial")["redirect_host"],"REDACTED_OR_RELATIVE")
        self.assertEqual(redirect_diagnostic("/some/file?key=secret","fixture","initial")["redirect_host"],"REDACTED_OR_RELATIVE")
