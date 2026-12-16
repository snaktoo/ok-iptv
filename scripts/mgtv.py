import hashlib, json, random, time, re, urllib.parse, urllib.request
TOKEN='43d3e5c41964bda54dc28f76783a32c1'
CXID='3qkilhzdj'
DID='30949d80-bb2b-4e2c-8a1a-dab5a482194e'
UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126 Safari/537.36'

def _get(url, headers=None, timeout=20):
    req=urllib.request.Request(url, headers=headers or {'User-Agent':UA})
    return urllib.request.urlopen(req, timeout=timeout).read()

def vcode_from_mv(mvhash):
    prefix=mvhash.split('.')[0]
    body=_get(f'https://www.douyu.com/mv/{mvhash}?_rsc=ok{random.randint(100,999)}',
              headers={'User-Agent':UA,'RSC':'1'}).decode('utf-8','ignore')
    m=re.search(re.escape(prefix)+r'\.([A-Za-z0-9]{8})\.([a-f0-9]{16})', body)
    return f'{prefix}.{m.group(1)}.{m.group(2)}' if m else None

def sign_params(vcode, definition=3):
    ts=str(int(time.time()*1000))
    nonce=ts+str(random.randint(0,999))
    s1=hashlib.sha1(f'{nonce}&token={TOKEN}&ts={ts}'.encode()).hexdigest()
    pdata=hashlib.sha1(f'sign_string={s1}&vcode={vcode}'.encode()).hexdigest()
    c=str(random.randint(0,99999)); t=str(int(time.time()))
    s=hashlib.md5(f'{c}{CXID}{t}{TOKEN}{vcode}{definition}1{pdata}'.encode()).hexdigest()
    q=dict(id=vcode, cxid=CXID, c=c, t=t, st='', ch_token='', tokenType=1, paySupport=1,
           abroad=0, definition=definition, fileSourceType=1, osType='ios', _support=10000000,
           openid='', rtype='douyu', did=DID, bizType=1, pdata=pdata, ts=ts, reqid=nonce, s=s)
    return urllib.parse.urlencode(q)

def sources(vcode, definition=3):
    d=json.loads(_get('https://cp.bz.mgtv.com/union/video/source?'+sign_params(vcode, definition)))
    if d.get('code') not in (200, None, 0): return []
    src=(d.get('data') or {}).get('abrSources') or []
    return src

def _all_sources(vcode, definition):
    d=json.loads(_get('https://cp.bz.mgtv.com/union/video/source?'+sign_params(vcode, definition)))
    dd=d.get('data') or {}
    out=[]
    for k in ('abrSources','videoSources','shadowSources'):
        out += [x for x in (dd.get(k) or []) if isinstance(x, dict)]
    return out

def best_hls(vcode):
    for de in (3,2,4):
        try: src=_all_sources(vcode, de)
        except Exception: continue
        cands=[s for s in src if s.get('url') and s.get('fileEx')=='.m3u8' and not s.get('needPay')]
        for s in cands:
            if (s.get('barName') or s.get('standardName'))=='超清': return s
        if cands: return cands[0]
    return None
