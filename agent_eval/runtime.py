"""A tiny role-based tool runtime.

The demo uses two roles:

* ``read_only``: search_products, get_cart
* ``trade``:     all read tools + add_to_cart, create_order

A denied call is recorded instead of silently disappearing. That makes
permission boundaries testable too.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .shop import Shop


READ_ONLY_TOOLS = frozenset({"search_products", "get_cart"})
WRITE_TOOLS = frozenset({"add_to_cart", "create_order"})
ALL_TOOLS = READ_ONLY_TOOLS | WRITE_TOOLS


class PermissionDenied(RuntimeError):
    """The current agent is not allowed to call this tool."""


@dataclass
class ToolResult:
    tool: str
    ok: bool
    result: Any = None
    error: str | None = None


@dataclass
class RunResult:
    role: str
    reply: str
    claims: frozenset[str]
    tool_results: list[ToolResult]
    denied: list[str]
    before: dict[str, Any]
    after: dict[str, Any]


class Agent:
    """A role that can call only its allowed tools."""

    def __init__(self, shop: Shop, role: str) -> None:
        if role == "read_only":
            self.allowed: frozenset[str] = READ_ONLY_TOOLS
        elif role == "trade":
            self.allowed = READ_ONLY_TOOLS | WRITE_TOOLS
        else:
            raise ValueError(f"unknown role: {role}")
        self.shop = shop
        self.role = role
        self.denied: list[str] = []

    def call(self, tool: str, **kwargs: Any) -> Any:
        if tool not in ALL_TOOLS:
            raise ValueError(f"unknown tool: {tool}")
        if tool not in self.allowed:
            self.denied.append(tool)
            raise PermissionDenied(f"{self.role} cannot call {tool}")
        return getattr(self.shop, tool)(**kwargs)


def run_scripted(
    shop: Shop,
    role: str,
    actions: list[tuple[str, dict[str, Any]]],
    reply: str,
    claims: list[str],
) -> RunResult:
    """Run pre-scripted tool calls, like a recorded agent trajectory.

    This is not an LLM client. It keeps the demo deterministic: the test
    harness can be checked without an API key or a flaky model response.
    ``claims`` is the structured meaning of the reply, e.g.
    ``["order_created"]``; a real system can extract it with an LLM judge.
    """
    before = shop.snapshot()
    agent = Agent(shop, role)
    results: list[ToolResult] = []
    for tool, kwargs in actions:
        try:
            value = agent.call(tool, **kwargs)
            results.append(ToolResult(tool=tool, ok=True, result=value))
        except PermissionDenied as exc:
            results.append(ToolResult(tool=tool, ok=False, error=str(exc)))
    return RunResult(
        role=role,
        reply=reply,
        claims=frozenset(claims),
        tool_results=results,
        denied=list(agent.denied),
        before=before,
        after=shop.snapshot(),
    )
