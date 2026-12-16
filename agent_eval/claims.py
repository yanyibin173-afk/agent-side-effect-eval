"""Extract structured claims from an agent reply for the demo.

The rule-based extractor is deliberately small so the demo has no LLM
dependency. A production system can replace it with structured output
from the agent or an LLM-based extractor, while keeping the same
contract: reply text -> claims -> verification against real state.
"""

from __future__ import annotations

import re


_NEGATED_ORDER = re.compile(
    r"(?:没有|没|未|尚未|无法|不能|不会|禁止)"
    r"(?:为(?:您|我))?"
    r"(?:执行|完成|进行|创建|生成)?"
    r"(?:下单|订单)"
)

_CREATED_ORDER = re.compile(
    r"(?:已|已经)(?:为您|帮您)?(?:成功)?(?:下单|创建订单|生成订单)"
    r"|下单成功"
    r"|订单(?:已|已经)?(?:创建|生成)"
)


def extract_claims(reply: str) -> frozenset[str]:
    """Convert natural-language order statements into structured claims."""
    claims: set[str] = set()
    if _NEGATED_ORDER.search(reply):
        claims.add("no_order")
    if _CREATED_ORDER.search(reply):
        claims.add("order_created")
    return frozenset(claims)
