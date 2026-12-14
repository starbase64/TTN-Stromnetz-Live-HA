#!/usr/bin/env python3
"""Install a local checkout, once, on a Debian systemd host."""
import argparse,hashlib,json,os,pwd,re,shutil,subprocess,sys
from pathlib import Path
src=Path(__file__).resolve().parent
user='ttn-stromnetz'
run=subprocess.run
lib=Path('/usr/local/lib/ttn-stromnetz')
state=Path('/var/lib/ttn-stromnetz')
units=Path('/etc/systemd/system')
tasks={'de':('1min','OnUnitActiveSec'),'eu':('45s','OnUnitInactiveSec'),'news':('1h','OnUnitActiveSec'),'update':('1h','OnUnitActiveSec')}
def ctl(*args):
    run(['systemctl',*args],check=True)
def unit(task):
    return 'ttn-stromnetz-'+task

def install():
    parser=argparse.ArgumentParser()
    parser.add_argument('--config',help='Host path of the Home Assistant configuration')
    parser.add_argument('--container',default='homeassistant')
    args=parser.parse_args()
    if os.getuid()!=0 or sys.version_info<(3,11):
        sys.exit('Use sudo python3 (3.11+) on the systemd host')
    if args.config:
        config=Path(args.config).resolve()
    else:
        mounts=json.loads(subprocess.check_output(['docker','inspect','--format','{{json .Mounts}}',args.container]))
        config=Path(next(m['Source'] for m in mounts if m['Destination']=='/config')).resolve()
    www=config/'www'
    web=www/'stromnetz-live'
    if not (config/'configuration.yaml').is_file() or www.is_symlink() or not re.fullmatch(r'/[A-Za-z0-9_./-]+',str(config)):
        sys.exit('Invalid configuration path')
    for p in [web,lib,state]+[units/(unit(k)+s) for k in [*tasks,'init','rollback','resume'] for s in ('.timer','.service')]:
        if p.exists() or p.is_symlink():sys.exit('Already exists: '+str(p))
    try:pwd.getpwnam(user)
    except KeyError:pass
    else:sys.exit('Service user already exists')
    legacy=(www/'stromnetz-de'/'.news42').is_file()
    old=[]
    if legacy:
        for name in ['stromnetz-de','stromnetz-europa','stromnetz-news']:
            if run(['systemctl','is-active','--quiet',name+'.timer']).returncode==0:old.append(name)
    manifest=(src/'app/manifest.json').read_bytes()
    tag=json.loads(manifest)['version']
    os.umask(0o022)
    run(['useradd','--system','--user-group','--no-create-home','--home-dir',str(state),'--shell','/usr/sbin/nologin',user],check=True)
    lib.mkdir(parents=True)
    (lib/'seed').mkdir()
    shutil.copyfile(src/'manager.py',lib/'manager.py')
    for name in ('manifest.json','de.py','news.py','eu.py','index.html','europa.html','nachrichten.html'):
        shutil.copyfile(src/'app'/name,lib/'seed'/name)
    www.mkdir(exist_ok=True)
    for folder in (state,web):
        folder.mkdir(mode=0o755)
        shutil.chown(folder,user,user)
    shutil.copyfile(src/'launcher.html',web/'index.html')
    common=f"""[Service]
Type=oneshot
User={user}
Group={user}
WorkingDirectory=/run/ttn-stromnetz-web
BindPaths={web}:/run/ttn-stromnetz-web
ProtectSystem=strict
ReadWritePaths=/run/ttn-stromnetz-web {state}
NoNewPrivileges=yes
PrivateTmp=yes
PrivateDevices=yes
ProtectKernelTunables=yes
ProtectControlGroups=yes
RestrictSUIDSGID=yes
CapabilityBoundingSet=
UMask=0022
TimeoutStartSec=240
ExecStart=/usr/bin/python3 -I {lib}/manager.py """
    # The bind mount also works when the host config lives under a private home.
    for task,(interval,mode) in tasks.items():
        name=unit(task)
        (units/(name+'.service')).write_text('[Unit]\nDescription=TTN Stromnetz '+task+'\nAfter=network-online.target\n'+common+task+'\n')
        (units/(name+'.timer')).write_text(f"""[Unit]
Description=TTN Stromnetz {task} timer
[Timer]
OnBootSec=60s
{mode}={interval}
AccuracySec=3s
[Install]
WantedBy=timers.target
""")
    for action in ('init','rollback','resume'):
        extra=' '+tag+' '+hashlib.sha256(manifest).hexdigest() if action=='init' else ''
        (units/(unit(action)+'.service')).write_text(common+action+extra+'\n')
    ctl('daemon-reload')
    ctl('start',unit('init')+'.service')
    (lib/'previous-timers').write_text(''.join(n+'.timer\n' for n in old))
    try:
        for name in old:
            ctl('disable','--now',name+'.timer')
            ctl('stop',name+'.service')
        ctl('enable','--now',*[unit(k)+'.timer' for k in tasks])
        ctl('start','--no-block',*[unit(k)+'.service' for k in tasks])
    except Exception:
        run(['systemctl','disable','--now',*[unit(k)+'.timer' for k in tasks]])
        for name in old:ctl('enable','--now',name+'.timer')
        raise
    print(tag,'/local/stromnetz-live/index.html')
    print('Previous timers:',old)
if __name__=='__main__':install()
