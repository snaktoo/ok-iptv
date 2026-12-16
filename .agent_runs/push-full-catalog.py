import os
import subprocess
import time
from pathlib import Path
repo=Path('/root/ok/gitee_ip')

def count(name):
    p=repo/'playlists'/name
    if not p.exists(): return 0
    return sum(1 for line in p.open(encoding='utf-8',errors='ignore') if line.startswith('#EXTINF'))

before={name:count(name) for name in ('huya_yiqikan.m3u','huya_yuanchuang.m3u','douyu_yuanchuangip.m3u','douyu_yiqikan.m3u')}
print('PRE_PUSH_COUNTS',before,flush=True)
try:
    subprocess.run(['git','add','README.md','scripts/make_lists.py','scripts/maintain.py','playlists/huya_yiqikan.m3u','playlists/huya_yuanchuang.m3u','playlists/douyu_yuanchuangip.m3u','playlists/douyu_yiqikan.m3u','playlists/index.m3u'],cwd=repo,check=True)
    diff=subprocess.run(['git','diff','--cached','--quiet'],cwd=repo)
    if diff.returncode==1:
        subprocess.run(['git','-c','user.name=bot','-c','user.email=bot@local','commit','-m','Publish full live-room catalog via VPS'],cwd=repo,check=True)
    result=subprocess.run(['git','push','origin','master'],cwd=repo,capture_output=True,text=True,timeout=300)
    print('PUSH_EXIT',result.returncode,flush=True)
    if result.stdout: print(result.stdout[-2000:],flush=True)
    if result.stderr: print(result.stderr[-2000:],flush=True)
except Exception as e:
    print('PUSH_ERROR',type(e).__name__,str(e),flush=True)
    raise
print('POST_PUSH_COUNTS',{name:count(name) for name in ('huya_yiqikan.m3u','huya_yuanchuang.m3u','douyu_yuanchuangip.m3u','douyu_yiqikan.m3u')},flush=True)
print('GIT_HEAD',subprocess.check_output(['git','log','-1','--oneline'],cwd=repo,text=True).strip(),flush=True)