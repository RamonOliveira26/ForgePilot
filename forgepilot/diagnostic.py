"""Export only known diagnostic classes. Arbitrary terminal text stays private."""
import re
from collections import Counter

PATTERN=re.compile(r'\b(AssertionError|TypeError|ValueError|SyntaxError|TimeoutError|ImportError|FAILED|FAILURE|ERROR|FAIL|error TS\d{4,5}|error)\b')


def summarize(chunks, code, limit=2400):
    pending=bytearray()
    counts=Counter()
    size=0
    truncated=False

    def classify(raw):
        line=re.sub(r'\x1b\[[\d;]*m','',raw.decode('utf8','replace'))
        match=PATTERN.search(line)
        if match:
            counts[match[0]]+=1

    for chunk in chunks:
        size+=len(chunk)
        for part in chunk.splitlines(keepends=True):
            if len(pending)+len(part)>16384:
                truncated=True
            pending.extend(part[:max(0,16384-len(pending))])
            if part.endswith((b'\n',b'\r')):
                classify(pending)
                pending.clear()
    classify(pending)
    lines=[]
    for kind,n in counts.items():
        line=f'{kind} x{n}'
        if sum(len(s)+1 for s in lines)+len(line)>limit:
            truncated=True
            break
        lines.append(line)
    text='\n'.join(lines)
    return dict(diagnostic=text,code=code,truncated=truncated,raw_bytes=size,
                bytes=len(text.encode()),ok=code==0 and not truncated and not counts)
