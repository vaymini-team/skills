"""Project approved local JSON inventory to bounded model-visible fields.
Capture permitted connector/CLI output to a redacted file before invoking this.
Not a connector interceptor, secret scanner, or authorization mechanism.
"""
import argparse
import json
from pathlib import Path

_FIELDS=('number','title','state','status','stage','repository','updated_at','updatedAt','sha','id')

def project_page(rows, offset=0, budget=2000):
    if not isinstance(rows,list) or type(offset) is not int or not 0<=offset<=len(rows) or type(budget) is not int or not 256<=budget<=2000:
        raise ValueError('Invalid inventory page')
    selected=[]
    for idx in range(offset,len(rows)):
        row=rows[idx]
        if not isinstance(row,dict): raise ValueError('Expected flat inventory objects')
        item={k:v for k,v in row.items() if k in _FIELDS and isinstance(v,(str,int,bool))}
        # Limit display titles, never silently truncate identifiers used for actions.
        if isinstance(item.get('title'),str) and len(item['title'])>160:
            item['title']=item['title'][:157]+'…'
        candidate=selected+[item]
        page={'items':candidate,'next_offset':idx+1 if idx+1<len(rows) else None}
        if len(json.dumps(page,ensure_ascii=False,separators=(',',':')).encode('utf-8'))>budget:
            if not selected: raise ValueError('Single projected item exceeds budget; narrow fields upstream')
            break
        selected=candidate
    end=offset+len(selected)
    return {'items':selected,'next_offset':end if end<len(rows) else None}

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('path'); p.add_argument('--offset',type=int,default=0); p.add_argument('--bytes',type=int,default=2000)
    a=p.parse_args()
    try: result=project_page(json.loads(Path(a.path).read_text(encoding='utf-8-sig')),a.offset,a.bytes)
    except (ValueError,OSError) as e: p.exit(2,f'Cannot project inventory: {type(e).__name__}\n')
    print(json.dumps(result,ensure_ascii=False,separators=(',',':')))

if __name__=='__main__': main()
