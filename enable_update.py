"""One-time Debian setup for the TTN dashboard's manual update action."""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path

NAME = 'ttn-stromnetz-update'
ACTION = 'ttn_stromnetz_update'
SIGNAL = '.ttn-stromnetz-update'
COMMAND = f'touch -c /config/{SIGNAL}'
UNIT = Path('/etc/systemd/system') / (NAME+'.path')

def insert(text):
    if re.search(r'(?m)^\s*ttn_stromnetz_update\s*:',text):
        if re.search(r'(?m)^ +ttn_stromnetz_update: '+re.escape(COMMAND)+r' *$',text):
            return text
        raise ValueError('Vorhandene Aktion prüfen')
    lines=text.splitlines(keepends=True)
    for i,line in enumerate(lines):
        if not re.match(r"""^['"]?shell_command['"]?\s*:""",line):
            continue
        if not re.fullmatch(r'shell_command:\s*(?:#.*)?',line.strip()):
            raise ValueError('Externen shell_command-Block laut README ergänzen und --configured verwenden')
        indent='  '
        for child in lines[i+1:]:
            if child.strip() and not child.lstrip().startswith('#'):
                indent=re.match(' *',child)[0] or '  '
                break
        lines[i]=line.rstrip('\n')+'\n'+indent+ACTION+': '+COMMAND+'\n'
        return ''.join(lines)
    return text.rstrip()+'\n\nshell_command:\n  '+ACTION+': '+COMMAND+'\n'

def path_unit(config):
    return f"""[Unit]
Description=TTN Stromnetz manual update request
[Path]
PathChanged={config}/{SIGNAL}
Unit={NAME}.service
[Install]
WantedBy=multi-user.target
"""

def replace(path,text):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False,mode='w') as f:
        f.write(text)
    prior=path.stat()
    os.chown(f.name,prior.st_uid,prior.st_gid)
    shutil.copymode(path,f.name)
    os.replace(f.name,path)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--container',default='homeassistant')
    parser.add_argument('--configured',action='store_true',help='YAML already configured separately')
    args=parser.parse_args()
    if os.getuid()!=0:sys.exit('Bitte mit sudo starten')
    def run(*cmd):subprocess.run(cmd,check=True)
    mounts=json.loads(subprocess.check_output(['docker','inspect','--format','{{json .Mounts}}',args.container]))
    mount=next(m for m in mounts if m['Destination']=='/config')
    config=Path(mount['Source']).resolve()
    if not mount['RW'] or not re.fullmatch('/[A-Za-z0-9_./-]+',str(config)):sys.exit('Konfigurationspfad prüfen')
    version=config/'www/stromnetz-live/version.json'
    yaml=config/'configuration.yaml'
    signal=config/SIGNAL
    if not version.is_file() or yaml.is_symlink() or not yaml.is_file():sys.exit('Installation prüfen')
    if json.loads(version.read_text()).get('state')=='hold':sys.exit('Updates pausiert. Zuerst Rollback prüfen.')
    if signal.is_symlink() or (signal.exists() and not signal.is_file()):sys.exit('Ungültige Signaldatei')
    if UNIT.is_symlink() or (UNIT.exists() and UNIT.read_text()!=path_unit(config)):sys.exit('Andere Path-Unit vorhanden')
    run('systemctl','start',NAME+'.service')
    print('Stromnetz:',version.read_text())
    original=yaml.read_text()
    edited=original if args.configured else insert(original)
    if edited!=original:
        backup=yaml.with_name('configuration.yaml.ttn-'+str(time.time_ns()))
        with backup.open('xb') as f:
            os.fchmod(f.fileno(),0o600)
            f.write(original.encode())
        print('Sicherung:',backup)
        if yaml.read_text()!=original:sys.exit('Konfiguration zwischenzeitlich geändert')
        replace(yaml,edited)
        try:
            run('docker','exec',args.container,'python','-m','homeassistant','--script','check_config','-c','/config')
        except BaseException:
            if yaml.read_text()==edited:replace(yaml,original)
            raise
    if not signal.exists():signal.touch(mode=0o644,exist_ok=False)
    if not UNIT.exists():
        with UNIT.open('x') as f:f.write(path_unit(config))
    run('systemctl','daemon-reload')
    run('systemctl','enable','--now',UNIT.name)
    run('systemctl','is-active',UNIT.name)
    print('Home Assistant einmal neu starten oder shell_command.reload aufrufen, falls bereits verfügbar.')

if __name__=='__main__':main()
