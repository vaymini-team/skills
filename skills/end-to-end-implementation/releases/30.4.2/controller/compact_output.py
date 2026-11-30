"""Standalone pre-context paging of an authorized local text log.
No commands, network, credential discovery or writes. Use approved/redacted logs only.
Run from skill root: python -m controller.compact_output LOG --offset 0
"""
import argparse
import json
import sys
from pathlib import Path


def page_file(path, offset=0, byte_budget=2000):
    if type(offset) is not int or offset<0 or type(byte_budget) is not int or not 4<=byte_budget<=2000:
        raise ValueError('Invalid offset or byte budget')
    with Path(path).open('r',encoding='utf-8-sig',errors='replace',newline='') as f:
        remaining=offset
        while remaining:
            skipped=f.read(min(remaining,8192))
            if not skipped: raise ValueError('Offset beyond end of file')
            remaining-=len(skipped)
        chunk=f.read(byte_budget+1)
    size=0; n=0
    for char in chunk:
        width=len(char.encode('utf-8'))
        if size+width>byte_budget: break
        size+=width; n+=1
    return {'text':chunk[:n],'payload_bytes':size,'next_offset':offset+n if n<len(chunk) else None}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('path'); p.add_argument('--offset',type=int,default=0); p.add_argument('--bytes',type=int,default=2000)
    a=p.parse_args()
    try: result=page_file(a.path,a.offset,a.bytes)
    except (OSError,ValueError) as e: p.exit(2,f'Cannot read requested page: {type(e).__name__}\n')
    sys.stdout.buffer.write((json.dumps(result,ensure_ascii=False)+"\n").encode("utf-8"))

if __name__=='__main__': main()
