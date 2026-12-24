# Called by the existing isolated HA timer. Only request missing or old feeds.
def local_grid():
    import tempfile
    path=Path('grid-local.json')

    try:db=json.loads(path.read_text())
    except (OSError,ValueError):db={}
    if db.get('_policy')==437 and path.exists() and 0<=time.time()-path.stat().st_mtime<900:return
    if db.get('_policy')!=437:db={}
    db={k:v for k,v in db.items() if k in providers or k in ('_checked','_belgian')}
    db['_policy']=437
    try:remote=json.loads(get('https://starbase64.github.io/TTN-Stromnetz-Live-HA/globe/global.json'))
    except Exception:remote={}
    def one(item):
        name,(fn,ttl,delay)=item
        if name=='EIA-930':
            key=os.getenv('EIA_API_KEY','').strip()
            def fn():
                try:return monitor()
                except Exception:
                    if not key:raise
                    return eia_api(key)
            delay=3600
        try:
            last=max(newest(remote.get(name,[0,[],[]])[1:]),newest(db.get(name,[0,[],[]])[1:]))
            if name=='EIA-930' and remote.get(name, [None])[-1] in ('Monitor','API') and 0<=time.time()-last<48*3600:return
            if name=="EIA-930" and db.get("_checked",0)>time.time()-3600:return
            if 0<=time.time()-last<max(1800,delay):return
            if name=='Elia Hz':
                if 0<=time.time()-last<48*3600 or time.time()-db.get('_belgian',0)<10800:return
                db['_belgian']=time.time()
            result=fn()
            if name=="EIA-930":db["_checked"]=time.time()
            if (last<newest(result) or (name=="EIA-930" and last==newest(result))) and newest(result)<=time.time():
                json.dumps(result,allow_nan=False)
                db[name]=[ttl,*result,'HA']
        except Exception as exc:print('Grid',name,type(exc).__name__)
    with ThreadPoolExecutor(5) as pool:list(pool.map(one,providers.items()))
    with tempfile.NamedTemporaryFile('w',dir='.',delete=False) as tmp:
        json.dump(db,tmp,allow_nan=False)
    os.chmod(tmp.name,0o644)
    os.replace(tmp.name,path)
