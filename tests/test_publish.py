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
            self.assertEqual(item["test"]["history"],"o")
            self.assertTrue((out/"discover/it/studio.html").exists())
            self.assertEqual(item["provider_license"],"unverified")
            self.assertNotIn("https://example.com/example",json.dumps(result))
            path=out/"discover/it"/(item["id"]+".html")
            self.assertTrue(path.exists())
            self.assertIn("&lt;script&gt;",path.read_text())
            self.assertNotIn("<script>",path.read_text())
            self.assertEqual(len(ElementTree.parse(out/"sitemap.xml").getroot()),18)
            status["url"].clear()
            publish_catalog.render(out,"https://example.com/",rows,status,cats,selection=[item["id"]])
            self.assertTrue(path.exists())
            self.assertEqual(len(ElementTree.parse(out/"sitemap.xml").getroot()),18)
    def test_discovery_evidence_and_paid_inventory(self):
        cats={"it":[["Test","Descrizione","Idea"]],"en":[["Test","Description","Idea"]]}
        rows=[[0,"Public example","https://example.com/doc","test","No","",0,"","Description",""],
              [0,"Unmapped","https://other.example/doc","test","No","",0,"","Description",""]]
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            inv=root/"discovery"; inv.mkdir()
            (inv/"review.tsv").write_text("name\tcategory\tkind\tofficial_documentation\tendpoint\tmethod\taccess\tevidence\tnotes\n"
               "Public example\t0\tstatic_json\thttps://example.com/doc\t\tGET\tno_key_documented\tdocumentation\tTest\n"
               "Unmapped\t0\tcandidate\thttps://other.example/doc\t\tGET\tno_key_documented\tdocumentation\tNot promoted\n"
               "Paid example\t0\tcandidate\thttps://paid.example/doc\t\tGET\tpaid_api_access\tdocumentation\tPaid\n")
            out=root/"out"
            result=publish_catalog.render(out,"https://catalog.example/",rows,{},cats,discovery_dir=inv)
            self.assertEqual(result["count"],2)
            self.assertEqual(result["items"][0]["resource_type"],"static_json")
            self.assertEqual(result["items"][0]["discovery_evidence"]["level"],"documentation")
            self.assertEqual(result["items"][1]["discovery_evidence"]["level"],"unmapped")
            self.assertNotIn("Paid example",json.dumps(result))
            paid=json.loads((out/"api/v1/paid-candidates.json").read_text())
            self.assertEqual(paid["count"],1)
            self.assertIn("Paid example",(out/"discover/it/paid.html").read_text())
            quality=json.loads((out/"api/v1/quality.json").read_text())
            self.assertEqual(quality["discovery_evidence"],{"documentation":1,"unmapped":1})
            self.assertEqual(quality["successful_endpoint_or_example_checks"],0)
    def test_pricing_review_exact_identity(self):
        cats={"it":[["Test","Descrizione","Idea"]],"en":[["Test","Description","Idea"]]}
        rows=[[0,"Same","https://example.com/doc","test","No","",0,"","Description",""],
              [0,"Same","https://other.example/doc","test","No","",0,"","Description",""]]
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            inv=root/"discovery"; inv.mkdir()
            review=inv/"pricing_reviews.tsv"
            header="category\tname\tdocumentation\tpricing\tsource\treviewed\tnotes\n"
            record="0\tSame\thttps://example.com/doc\tfree_tier\thttps://example.com/pricing\t2027-01-01\t100/day\n"
            review.write_text(header+record)
            out=root/"out"
            result=publish_catalog.render(out,"https://catalog.example/",rows,{},cats,discovery_dir=inv)
            self.assertEqual(result["items"][0]["pricing"]["pricing"],"free_tier")
            self.assertEqual(result["items"][1]["pricing"]["pricing"],"unknown")
            index=json.loads((out/"api/v1/index.json").read_text())
            self.assertEqual([r["pricing"] for r in index["items"]],["free_tier","unknown"])
            free=(out/"discover/it/free.html").read_text()
            self.assertIn("Piano gratuito con limiti (1)",free)
            self.assertIn("https://example.com/pricing",free)
            self.assertNotIn("https://other.example/doc",free)
            self.assertIn("Free plan with limits (1)",(out/"discover/en/free.html").read_text())
            review.write_text(header+record.replace("free_tier","development_only"))
            publish_catalog.render(out,"https://catalog.example/",rows,{},cats,discovery_dir=inv)
            self.assertIn("Solo sviluppo e test gratuiti (1)",(out/"discover/it/free.html").read_text())
            review.write_text(header+record.replace("https://example.com/pricing","http://example.com/pricing"))
            with self.assertRaises(ValueError):
                publish_catalog.render(out,"https://catalog.example/",rows,{},cats,discovery_dir=inv)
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
