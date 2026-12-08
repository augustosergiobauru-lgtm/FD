import hashlib,tempfile,unittest
from pathlib import Path
from PIL import Image
from crest_assets import package

class CrestAssetsTest(unittest.TestCase):
    def test_offline_validation(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);file=root/"fixture.png"
            Image.new("RGBA",(16,16),(255,0,0,255)).save(file)
            item=dict(kind="club",id="Q1",status="approved",source="https://example.invalid/test",license="test",author="test",rights_evidence="test fixture only",file=file.name,sha256=hashlib.sha256(file.read_bytes()).hexdigest(),from_year=2000,to_year=2010)
            self.assertEqual(package([item|{"status":"pending"}],{("club","Q1")},root,root/"out"),[])
            result=package([item],{("club","Q1")},root,root/"out")
            self.assertEqual((root/"out"/result[0]["asset"]).read_bytes(),file.read_bytes())
            with self.assertRaises(ValueError): package([item,item|{"from_year":2009}],{("club","Q1")},root,root/"out")
            with self.assertRaises(ValueError): package([item|{"sha256":"0"*64}],{("club","Q1")},root,root/"out")
