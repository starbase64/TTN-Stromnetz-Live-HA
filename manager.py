"""Non-root dispatcher and release updater. Python 3.11+."""
import hashlib, json, os, re, shutil, sys, tempfile, time, urllib.request
from pathlib import Path

REPO = "starbase64/TTN-Stromnetz-Live-HA"
FILES = ("index.html", "europa.html", "nachrichten.html", "de.py", "eu.py", "news.py")
WEB = Path.cwd()
STATE = Path("/var/lib/ttn-stromnetz")
TAG = r"v[0-9]{1,5}\.[0-9]{1,5}\.[0-9]{1,5}"

def number(tag):
    if not re.fullmatch(TAG, tag):
        raise ValueError("Invalid version")
    return tuple(map(int, tag[1:].split(".")))

def get(url):
    request = urllib.request.Request(url, headers={"User-Agent":"TTN-Stromnetz-HA"})
    with urllib.request.urlopen(request, timeout=20) as response:
        data = response.read(2000001)
    if len(data)>2000000:
        raise ValueError("Oversized download")
    return data

def store(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        out.write(data)
    os.chmod(out.name, 0o644)
    os.replace(out.name,path)

def current():
    path=WEB/"version.json"
    if not path.exists():
        return {}
    s=json.loads(path.read_text())
    number(s["version"])
    return s

def report(s, state):
    store(WEB/"version.json", json.dumps(dict(s,state=state,checked=int(time.time()))).encode())

def sha(data):
    return hashlib.sha256(data).hexdigest()

def stage(tag, digest, read):
    number(tag)
    raw=read("manifest.json")
    if sha(raw)!=digest:
        raise ValueError("Manifest checksum mismatch")
    manifest=json.loads(raw)
    if manifest["version"]!=tag or manifest["format"]!=1 or set(manifest["files"])!=set(FILES):
        raise ValueError("Incompatible manifest")
    files={}
    for name in FILES:
        data=read(name)
        if sha(data)!=manifest["files"][name]:
            raise ValueError("Checksum mismatch: "+name)
        if name.endswith(".py"):
            compile(data,name,"exec")
        elif b'id="releaseState"' not in data or b"</html>" not in data:
            raise ValueError("Incomplete HTML")
        files[name]=data
    for root,ext in [(STATE,'.py'),(WEB,'.html')]:
        target=root/tag
        if target.exists():
            if not all((target/f).read_bytes()==v for f,v in files.items() if f.endswith(ext)):
                raise ValueError("Version already exists with different contents")
            continue
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            dest=Path(tmp)/tag
            dest.mkdir(mode=0o755)
            for name,data in files.items():
                if name.endswith(ext):
                    store(dest/name,data)
            dest.rename(target)

def update():
    old=current()
    if old.get('state')=='hold':
        return
    try:
        release=json.loads(get('https://api.github.com/repos/'+REPO+'/releases/latest'))
        tag=release["tag_name"]
        if release["draft"] or release["prerelease"]:
            raise ValueError('Not a stable release')
        if number(tag)<=number(old["version"]):
            report(old,"ok")
            return
        digest=re.search(r'(?m)^Manifest-SHA256: ([0-9a-f]{64})\s*$',release["body"] or "")
        if not digest:
            raise ValueError("Missing release checksum")
        stage(tag,digest[1],lambda f:get(f'https://raw.githubusercontent.com/{REPO}/{tag}/app/{f}'))
        report(dict(version=tag,previous=old["version"]),"ok")
        print("Activated",tag)
    except Exception:
        report(old,"error")
        raise

def main(cmd):
    if os.getuid()==0:
        sys.exit("Run as ttn-stromnetz")
    if cmd in ("de","eu","news"):
        path=STATE/current()["version"]/(cmd+".py")
        os.execv(sys.executable,[sys.executable,"-I",str(path)])
    import fcntl
    with (STATE/"lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if cmd=="update":
            update()
        elif cmd=="rollback":
            old=current()
            tag=old["previous"]
            number(tag)
            if not all(((STATE if f.endswith('.py') else WEB)/tag/f).is_file() for f in FILES):
                raise ValueError('Previous release incomplete')
            report(dict(version=tag,previous=old['version']),"hold")
        elif cmd=="resume":
            report(current(),"initial")
            update()
        elif cmd=="init":
            tag,digest=sys.argv[2:]
            number(tag)
            if current():
                raise ValueError('Already installed')
            stage(tag,digest,lambda f:(Path(__file__).parent/'seed'/f).read_bytes())
            report(dict(version=tag),"initial")
        else:
            raise ValueError(cmd)

if __name__=="__main__":
    main(sys.argv[1])
