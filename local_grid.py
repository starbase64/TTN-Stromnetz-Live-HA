# Called by the existing isolated HA timer. Only request missing or old feeds.
def local_grid():
    import tempfile
    path=Path('grid-local.json')
    if path.exists() and time.time()-path.stat().st_mtime<900:return
    try:db=json.loads(path.read_text())
    except (OSError,ValueError):db={}
    try:remote=json.loads(get('https://starbase64.github.io/TTN-Stromnetz-Live-HA/globe/global.json'))
    except Exception:remote={}
    def one(item):
        name,(fn,ttl,delay)=item
        if name=='EIA-930':
            key=os.getenv('EIA_API_KEY','').strip()
            if not key:return
            fn=lambda:eia_api(key)
            delay=3600
        try:
            last=max(newest(remote.get(name,[0,[],[]])[1:]),newest(db.get(name,[0,[],[]])[1:]))
            if 0<=time.time()-last<max(1800,delay):return
            result=fn()
            if last<newest(result)<=time.time():
                json.dumps(result,allow_nan=False)
                db[name]=[ttl,*result,'HA']
        except Exception as exc:print('Grid',name,type(exc).__name__)
    with ThreadPoolExecutor(5) as pool:list(pool.map(one,providers.items()))
    with tempfile.NamedTemporaryFile('w',dir='.',delete=False) as tmp:
        json.dump(db,tmp,allow_nan=False)
    os.chmod(tmp.name,0o644)
    os.replace(tmp.name,path)
