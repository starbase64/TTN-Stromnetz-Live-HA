"""Prepare the checksums before tagging a release."""
from pathlib import Path
import sys,json
from manager import FILES,number,sha
tag=sys.argv[1]
number(tag)
root=Path(__file__).parent/'app'
files={name:sha((root/name).read_bytes()) for name in FILES}
manifest=(json.dumps(dict(format=1,version=tag,files=files),indent=2)+'\n').encode()
(root/'manifest.json').write_bytes(manifest)
print('Manifest-SHA256:',sha(manifest))
