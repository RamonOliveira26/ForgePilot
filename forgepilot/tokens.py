"""Partial counters are never extrapolated to subscription costs."""
from dataclasses import dataclass, asdict
from pathlib import Path


@dataclass(frozen=True)
class Usage:
    source: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    estimated: bool = False

    def __post_init__(self):
        for n in (self.input_tokens, self.output_tokens):
            if n is not None and (type(n) is not int or n < 0):
                raise ValueError("invalid usage")


def aggregate(events, cumulative=False):
    seen = {}
    for ident, usage in events:
        if seen.setdefault(ident, usage) != usage:
            raise ValueError("event conflict")
    rows = list(seen.values())
    if len({(r.source, r.estimated) for r in rows}) > 1:
        raise ValueError("mixed provenance")

    def total(field):
        nums = [getattr(r, field) for r in rows]
        if not nums or None in nums:
            return None
        if cumulative and nums != sorted(nums):
            raise ValueError("counter reset")
        return nums[-1] if cumulative else sum(nums)
    return Usage(rows[0].source if rows else 'unknown', total('input_tokens'),
                 total('output_tokens'), bool(rows and rows[0].estimated))


def measure(text, tokenizer=None, cap=None):
    size = len(text.encode())
    count = None if tokenizer is None else len(tokenizer(text))
    if cap is not None and (count is None or count > cap):
        raise ValueError("unverified or excessive usage")
    return dict(bytes=size, estimated_tokens=count, over_target=size > 18000,
                provider_usage=None, cost=None)


def cli(args):
    if args[1:] and args[1] == 'benchmark':
        from .benchmark import benchmark
        if args[2:] != ['--offline']:
            raise ValueError("use --offline")
        return benchmark()
    if len(args) != 3 or args[1] != 'inspect':
        raise SystemExit('tokens inspect FILE')
    with Path(args[2]).open('rb') as f:
        data = f.read(2000001)
    if len(data) > 2000000:
        raise ValueError("size")
    return measure(data.decode())
