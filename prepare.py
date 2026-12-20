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
    embed(page)
files={name:sha((root/name).read_bytes()) for name in FILES}
manifest=(json.dumps(dict(format=1,version=tag,files=files),indent=2)+'\n').encode()
(root/'manifest.json').write_bytes(manifest)
print('Manifest-SHA256:',sha(manifest))
