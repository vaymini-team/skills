"""Bounded model-visible evidence bridge. Host owns authorization and durable storage.
No network calls or tokenizer bundled. A byte budget is conservative, not a token count.
"""
from dataclasses import dataclass
from .closure_focus import EvidenceRead, retrieval_gate

@dataclass(frozen=True)
class EvidencePage:
    action: str
    text: str = ''
    evidence_ref: str = ''
    next_offset: int | None = None


def read_page(adapter, request: EvidenceRead, *, offset=0, evidence_ref='', byte_budget=2000):
    """Allowlisted host read + durable raw storage, then a bounded UTF-8 page.
    Host validates current identity, permission and cache/ref binding on each read.
    Offsets count characters; continuation is explicit, never silently discarded.
    """
    if not isinstance(request, EvidenceRead) or not isinstance(offset,int) or offset<0 or not isinstance(byte_budget,int) or not 4<=byte_budget<=2000:
        return EvidencePage('NARROW_QUERY')
    action=retrieval_gate(request)
    if action=='NARROW_QUERY': return EvidencePage(action)
    if action=='REUSE_CACHED_EVIDENCE' and not evidence_ref:
        return EvidencePage(action) # Host must use the verified cache receipt, not re-read source.
    if adapter.authorize_evidence_read(request, evidence_ref) is not True:
        return EvidencePage('RECONCILE_EVIDENCE_ACCESS')
    if not evidence_ref:
        if offset: return EvidencePage('RECONCILE_EVIDENCE_REFERENCE')
        evidence_ref=adapter.capture_targeted_evidence(request)
    if not isinstance(evidence_ref,str) or not evidence_ref.strip():
        return EvidencePage('RECONCILE_EVIDENCE_REFERENCE')
    # Host validates this reference against the exact source, revision and scope.
    # It returns no more than byte_budget characters from durable storage.
    chunk, more=adapter.read_evidence_chunk(request,evidence_ref,offset,byte_budget)
    if not isinstance(chunk,str) or len(chunk)>byte_budget or type(more) is not bool or (more and not chunk):
        return EvidencePage('RECONCILE_EVIDENCE_REFERENCE')
    n=0; size=0
    for char in chunk:
        width=len(char.encode('utf-8'))
        if size+width>byte_budget: break
        size+=width; n+=1
    return EvidencePage('READ_TARGETED',chunk[:n],evidence_ref,offset+n if n<len(chunk) or more else None)
