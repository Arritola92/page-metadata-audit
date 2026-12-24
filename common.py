"""Bounded input observations and portable output helpers."""
from pathlib import Path
import csv
import json
from urllib.parse import urlsplit
MAX_BYTES=2*1024*1024
def valid_url(url):
    if not isinstance(url,str): raise ValueError('URL must be text')
    p=urlsplit(url)
    if p.scheme not in ('http','https') or not p.hostname or p.username is not None or p.password is not None or any(ord(c)<32 for c in url):
        raise ValueError('Use HTTP(S) URLs without embedded credentials or control characters')
    return url
def observations(path):
    path=Path(path).resolve()
    if path.stat().st_size>MAX_BYTES: raise ValueError('Manifest exceeds 2 MiB')
    value=json.loads(path.read_text(encoding='utf-8'))
    if value.get('mode') not in ('demo','capture','manual'): raise ValueError('Unknown manifest mode')
    pages=value.get('pages')
    if not isinstance(pages,list) or not 1<=len(pages)<=10: raise ValueError('Use 1 to 10 explicit page observations')
    result=[]
    for number,page in enumerate(pages,1):
        url=valid_url(page['url'])
        record={'page':number,'url':url,'captured_at':page.get('captured_at'),'mode':value['mode']}
        code=page.get('http_status')
        accepted=(page.get('status')=='completed' and page.get('success') is True and type(code) is int and 200<=code<300 and page.get('truncated') is False)
        if not accepted:
            result.append((dict(record,observation_status='not_checked',reason='unaccepted_observation'),None));continue
        if not isinstance(page.get('path'),str) or not page['path']:
            result.append((dict(record,observation_status='not_checked',reason='missing_content'),None));continue
        file=(path.parent/page['path']).resolve();file.relative_to(path.parent)
        if file.stat().st_size>MAX_BYTES:
            result.append((dict(record,observation_status='not_checked',reason='content_too_large'),None));continue
        try: text=file.read_text(encoding='utf-8')
        except UnicodeDecodeError:
            result.append((dict(record,observation_status='not_checked',reason='invalid_utf8'),None));continue
        if not text.strip():
            result.append((dict(record,observation_status='not_checked',reason='empty_content'),None));continue
        result.append((dict(record,observation_status='checked',path=page['path']),text))
    return value['mode'],result
def dump(path,value):
    Path(path).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def csv_value(value):
    text=str(value if value is not None else '')
    return "'"+text if text.lstrip(' \t\r\n').startswith(tuple('=+-@＝＋－＠')) or text.startswith(('\t','\r','\n')) else text
def write_csv(path,fields,rows):
    with Path(path).open('w',encoding='utf-8',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
        for row in rows: writer.writerow({key:csv_value(row.get(key,'')) for key in fields})
