import unittest
from datetime import date
from unittest.mock import patch
from transitflow.history import CATALOG,partition_url,permitted_archive_url,open_public,NoArchiveRedirect
class ArchiveURLTests(unittest.TestCase):
    def test_fixed_https_sources(self):
        self.assertTrue(permitted_archive_url(CATALOG))
        self.assertTrue(permitted_archive_url(partition_url(date(2026,10,6))))
    def test_untrusted_urls_rejected_before_network(self):
        for url in ("file:///etc/passwd","http://data.transitlab.nyc/v1/catalog.json",CATALOG+"?x=1",CATALOG.replace("data.transitlab.nyc","example.com"),partition_url(date(2026,10,6)).replace("month=10","month=11")):
            with patch("transitflow.history.build_opener") as opener:
                with self.assertRaises(ValueError):
                    open_public(url)
                opener.assert_not_called()
    def test_redirect_not_followed(self):
        self.assertIsNone(NoArchiveRedirect().redirect_request(None,None,302,"",None,"https://example.com"))
