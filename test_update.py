import os, json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import manager as m

class TestUpdate(unittest.TestCase):
    def test_release(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            app=Path(__file__).parent/'app'
            mock={n:(app/n).read_bytes() for n in m.FILES}
            manifest=json.loads((app/'manifest.json').read_text())
            version=manifest['version']
            with patch.object(m,'WEB',root),patch.object(m,'STATE',root/'state'),patch.object(os,'getuid',return_value=1001):
                m.STATE.mkdir()
                m.stage(version,m.sha((app/'manifest.json').read_bytes()),lambda n:(app/n).read_bytes())
                m.report(dict(version=version),'initial')
                tag='v99.0.0'
                manifest['version']=tag
                mock['manifest.json']=json.dumps(manifest).encode()
                release=dict(body='Manifest-SHA256: '+m.sha(mock['manifest.json']),tag_name=tag,draft=False,prerelease=False)
                def get(url):
                    if url.endswith('/latest'):return json.dumps(release).encode()
                    return mock[url.split('/')[-1]]
                with patch.object(m,'get',get):
                    with patch.dict(mock,{'news.py':b'invalid'}):
                        self.assertRaises(ValueError,m.update)
                        self.assertEqual(m.current()['version'],version)
                    m.update()
                    self.assertEqual(m.current()['version'],tag)
                    m.main('rollback')
                    m.update()
                    self.assertEqual(m.current()['version'],version)
                    self.assertEqual(m.current()['state'],'hold')
                    m.main('resume')
                    self.assertEqual(m.current()['version'],tag)
                    release['prerelease']=True
                    self.assertRaises(ValueError,m.update)
                    self.assertEqual(m.current()['version'],tag)

if __name__=='__main__':unittest.main()
