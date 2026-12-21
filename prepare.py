"""Prepare the checksums before tagging a release."""
from pathlib import Path
import sys,json
from manager import FILES,number,sha
tag=sys.argv[1]
number(tag)
root=Path(__file__).parent/'app'
# Keep HA releases self-contained (the updater accepts exactly six files).
import re
from integrate import embed
theme=(root.parent/"theme.html").read_text().strip()
for page in root.glob("*.html"):
    html,n=re.subn(r"<!-- theme:start -->.*?<!-- theme:end -->",lambda _:theme,page.read_text(),flags=re.S)
    if n!=1: raise ValueError(page)
    page.write_text(html)
    embed(page,tag)
# Bundle HA fallback collectors into the signed six-file update.
eu=root/'eu.py'
base=eu.read_text().split('# local-grid:start')[0].split("if __name__=='__main__':")[0]
reports=(root.parent/'grid_reports.py').read_text().split('def publish():')[0]
reports=reports.replace('timeout=40','timeout=9')
eu.write_text(base+'# local-grid:start\n'+reports+(root.parent/'local_grid.py').read_text()+'''
if __name__=='__main__':
    try: run()
    finally:
        try: weather()
        finally: local_grid()
''')
for name in FILES:
    size=(root/name).stat().st_size
    if size>2_000_000:raise ValueError(f'{name} exceeds installed updater limit ({size} bytes)')
files={name:sha((root/name).read_bytes()) for name in FILES}
manifest=(json.dumps(dict(format=1,version=tag,files=files),indent=2)+'\n').encode()
(root/'manifest.json').write_bytes(manifest)
print('Manifest-SHA256:',sha(manifest))
