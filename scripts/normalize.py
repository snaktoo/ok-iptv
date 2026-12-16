#!/usr/bin/env python3
"""规范化 group-title：把上游写进分组的剧情简介/更新集数剔除，归并到标准分类"""
import os,re
PL=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','playlists')
KNOWN={'动漫','电视剧','综艺','电影','纪录片','教育','游戏','音乐','生活','娱乐','体育','少儿','资讯','直播','影视'}
TARGETS=['index.m3u']

def fix_group(g):
    if '|' not in g: return g
    base=g.split('/',1)[0] if '/' in g else '直播'
    parts=[p.strip() for p in g.split('|')]
    for p in parts:
        if p in KNOWN: return f'{base}/{p}'
    for p in parts:
        if p and not p.startswith('更新至') and len(p)<=8: return f'{base}/{p}'
    return base

total=0
for fn in TARGETS:
    p=os.path.join(PL,fn)
    if not os.path.exists(p): continue
    before=os.path.getsize(p); out=[]; n=0
    for line in open(p,encoding='utf-8',errors='ignore'):
        m=re.search(r'group-title="([^"]*)"',line)
        if m:
            g=m.group(1); ng=fix_group(g)
            if ng!=g:
                line=line.replace(f'group-title="{g}"',f'group-title="{ng}"',1); n+=1
        out.append(line)
    open(p,'w',encoding='utf-8').writelines(out)
    after=os.path.getsize(p)
    print(f'{fn}: 规范化 {n} 条, {before}->{after}B'); total+=n
print('done, total',total)
