#!/usr/bin/env python3
"""Inspect metadata declarations in a small saved HTML inventory."""
import argparse
from collections import Counter,defaultdict
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from common import dump,observations,write_csv


class Metadata(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.titles=[];self.descriptions=[];self.headings=[];self.canonicals=[]
        self.active=None;self.text=[];self.suppressed=0
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style'):self.suppressed+=1
        if self.suppressed:return
        attrs=dict(attrs)
        if tag in ('title','h1'):
            if self.active is not None:raise ValueError('Overlapping title or H1 markup')
            self.active=tag;self.text=[]
        elif tag=='meta' and (attrs.get('name') or '').lower()=='description':
            self.descriptions.append(attrs.get('content') or '')
        elif tag=='link' and 'canonical' in (attrs.get('rel') or '').lower().split():
            self.canonicals.append(attrs.get('href') or '')
    def handle_endtag(self,tag):
        if tag in ('script','style') and self.suppressed:
            self.suppressed-=1;return
        if not self.suppressed and tag==self.active:
            value=' '.join(''.join(self.text).split())
            (self.titles if tag=='title' else self.headings).append(value)
            self.active=None;self.text=[]
    def handle_data(self,data):
        if self.active and not self.suppressed:self.text.append(data)


def inspect_html(text):
    parser=Metadata();parser.feed(text);parser.close()
    issues=[]
    if parser.active:issues.append('unclosed_title_or_h1')
    for field,values in [('title',parser.titles),('description',parser.descriptions),('h1',parser.headings),('canonical',parser.canonicals)]:
        if not values:issues.append('missing_'+field)
        elif len(values)>1:issues.append('multiple_'+field)
        if any(not value.strip() for value in values):issues.append('empty_'+field)
    if len(set(parser.canonicals))>1:issues.append('conflicting_canonicals')
    for value in parser.canonicals:
        parsed=urlsplit(value)
        if not parsed.scheme:issues.append('relative_canonical_requires_review')
        elif parsed.scheme not in ('http','https') or not parsed.hostname or parsed.username is not None or parsed.password is not None:
            issues.append('unsupported_canonical')
        if parsed.fragment:issues.append('canonical_fragment_requires_review')
    return {'titles':parser.titles,'descriptions':parser.descriptions,'h1':parser.headings,'canonicals':parser.canonicals,'issues':sorted(set(issues))}


def run(manifest,out):
    mode,pages=observations(manifest);rows=[]
    for source,text in pages:
        if text is None:rows.append(dict(source,status='not_checked',issues=[source['reason']]));continue
        try:result=inspect_html(text)
        except ValueError as error:
            rows.append(dict(source,status='needs_review',issues=['unsupported_markup'],details=str(error)));continue
        rows.append(dict(source,**result))
    groups=[]
    for field in ('titles','descriptions'):
        indexed=defaultdict(list)
        for row in rows:
            values=row.get(field,[])
            if len(values)==1 and values[0].strip():indexed[values[0].strip().casefold()].append(row)
        for value,matches in indexed.items():
            # Count distinct observations; duplicates within one page are separate issues.
            if len(matches)>1:
                groups.append({'field':field,'normalized_value':value,'pages':[x['page'] for x in matches],'urls':[x['url'] for x in matches]})
                for row in matches:row['issues'].append('duplicate_'+field)
    for row in rows:
        if row.get('status')!='not_checked':row['status']='needs_review' if row['issues'] else 'ok'
    counts=dict(Counter(r['status'] for r in rows))
    result={'mode':mode,'summary':counts,'pages':rows,'duplicate_groups':groups,
            'scope':'Returned HTML declarations only; no ranking, canonical-selection or rendered-visibility guarantee.'}
    out=Path(out);out.mkdir(parents=True,exist_ok=False);dump(out/'report.json',result)
    export=[]
    for row in rows:
        export.append({'page':row['page'],'url':row['url'],'status':row['status'],'title':' | '.join(row.get('titles',[])),
            'description':' | '.join(row.get('descriptions',[])),'h1_count':len(row.get('h1',[])),
            'canonical':' | '.join(row.get('canonicals',[])),'issues':'; '.join(row['issues'])})
    write_csv(out/'report.csv',['page','url','status','title','description','h1_count','canonical','issues'],export)
    (out/'report.md').write_text('# Metadata declaration report\n\nMode: '+mode+'.\n\n'
        +'| Page | Status | Issues |\n|---|---|---|\n'
        +''.join(f"| {r['page']} | {r['status']} | {'; '.join(r['issues'])} |\n" for r in rows)
        +'\nUse report.json for source URLs, exact observed values and duplicate groups. Review findings before changing templates.\n',encoding='utf-8')
    return counts


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    for name in ('demo','audit'):
        command=sub.add_parser(name);command.add_argument('--out',type=Path,required=True)
        if name=='audit':command.add_argument('--manifest',type=Path,required=True)
    args=parser.parse_args()
    try:summary=run(Path(__file__).parent/'fixtures/manifest.json' if args.command=='demo' else args.manifest,args.out)
    except (OSError,ValueError,KeyError,TypeError) as error:parser.exit(1,str(error)+'\n')
    print(__import__('json').dumps(summary,sort_keys=True));print('Report: '+str(args.out/'report.md'))
    return 0 if args.command=='demo' else (2 if summary.get('needs_review') or summary.get('not_checked') else 0)
if __name__=='__main__':raise SystemExit(main())
