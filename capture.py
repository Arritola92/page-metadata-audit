#!/usr/bin/env python3
"""Save bounded page observations using the pinned Crawl SDK."""
import argparse
from datetime import datetime,timezone
import os
from pathlib import Path
from common import dump,valid_url
FORMAT='rawData'
def capture(urls,out,client):
    from nstdata_ai_crawl import ScrapeRequestDto,NstDataApiError
    if not 1<=len(urls)<=10 or len(set(urls))!=len(urls): raise ValueError('Use 1 to 10 distinct explicit URLs')
    for url in urls:valid_url(url)
    out=Path(out);out.mkdir(parents=True,exist_ok=False);(out/'pages').mkdir()
    records=[]
    try:
        for number,url in enumerate(urls,1):
            record={'url':url,'captured_at':datetime.now(timezone.utc).isoformat(),'status':'error','success':False,'http_status':None,'truncated':None}
            try:
                task=client.submit_scrape_task_sync(ScrapeRequestDto(url=url,formats=[FORMAT],onlyMainContent=False,timeout=60000))
                record.update(status=task.status,success=task.success,task_id=task.id)
                data=task.data
                if data is not None:
                    record.update(http_status=data.metadata.statusCode if data.metadata else None,truncated=data.truncated)
                    if task.status=='completed' and task.success is True:
                        body=data.get_raw_data() if FORMAT=='rawData' else data.get_html()
                        if body is not None:
                            raw=body if isinstance(body,bytes) else body.encode('utf-8')
                            if len(raw)>2*1024*1024:record['error_kind']='content_too_large'
                            else:
                                relative=f'pages/{number:03d}.html';(out/relative).write_bytes(raw);record['path']=relative
            except NstDataApiError as error:record['error_kind']=error.kind
            records.append(record)
    finally:dump(out/'manifest.json',{'mode':'capture','format':FORMAT,'pages':records})
    return records
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--urls',type=Path,required=True);parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();token=os.environ.get('NSTDATA_API_TOKEN')
    if not token:parser.exit(1,'Set NSTDATA_API_TOKEN in your environment.\n')
    from nstdata_ai_crawl import NstDataClient
    try:
        urls=[s.strip() for s in args.urls.read_text().splitlines() if s.strip() and not s.lstrip().startswith('#')]
        with NstDataClient(token,max_response_bytes=4*1024*1024) as client:rows=capture(urls,args.out,client)
    except (OSError,ValueError) as error:parser.exit(1,str(error)+'\n')
    print(f'Wrote {len(rows)} observations. Inspect {args.out}/manifest.json before analysis.')
    return 0 if all(row.get('path') for row in rows) else 2
if __name__=='__main__':raise SystemExit(main())
