import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
from xml.etree import ElementTree
import publish_catalog
import netguard
import socket

class PublishTests(unittest.TestCase):
    def test_build(self):
        cats={"it":[["Test","Descrizione","Idea"]],"en":[["Test","Description","Idea"]]}
        rows=[[0,"A <script>","https://example.com/doc","<hello>","No","1",1,"https://example.com/example","Description",""]]
        status={"data":"2027-01-01","url":{"https://example.com/example":["ok",200,100,"o"]}}
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)
            result=publish_catalog.render(out,"https://example.com/",rows,status,cats)
            self.assertEqual(result["count"],1)
            item=result["items"][0]
            self.assertEqual(item["test"]["kind"],"example")
            self.assertEqual(item["provider_license"],"unverified")
            self.assertNotIn("https://example.com/example",json.dumps(result))
            path=out/"discover/it"/(item["id"]+".html")
            self.assertTrue(path.exists())
            self.assertIn("&lt;script&gt;",path.read_text())
            self.assertNotIn("<script>",path.read_text())
            self.assertEqual(len(ElementTree.parse(out/"sitemap.xml").getroot()),10)
            status["url"].clear()
            publish_catalog.render(out,"https://example.com/",rows,status,cats,selection=[item["id"]])
            self.assertTrue(path.exists())
            self.assertEqual(len(ElementTree.parse(out/"sitemap.xml").getroot()),10)
    def test_pinned_connection(self):
        public=(socket.AF_INET,socket.SOCK_STREAM,6,"",("93.184.216.34",443))
        private=(socket.AF_INET,socket.SOCK_STREAM,6,"",("127.0.0.1",443))
        sock=MagicMock()
        with patch("netguard.socket.getaddrinfo",return_value=[public]) as resolve,patch("netguard.socket.socket",return_value=sock):
            self.assertIs(netguard.pinned_connect(("example.org",443),5),sock)
            sock.connect.assert_called_once_with(("93.184.216.34",443))
            self.assertEqual(resolve.call_count,1)
        with patch("netguard.socket.getaddrinfo",return_value=[private]),patch("netguard.socket.socket") as make:
            with self.assertRaises(ValueError):netguard.pinned_connect(("example.org",443),5)
            make.assert_not_called()
        with patch("netguard.socket.getaddrinfo",side_effect=[[public],[private]]),patch("netguard.socket.socket") as make:
            netguard.public_url("https://example.org")
            with self.assertRaises(ValueError):netguard.pinned_connect(("example.org",443),5)
            make.assert_not_called()

if __name__=="__main__":
    unittest.main()
