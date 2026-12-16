"""Deterministic assertions for the end-to-end demo."""

from __future__ import annotations

from dataclasses import dataclass, field

from .runtime import RunResult


@dataclass
class Expectation:
    """What should be true after the user's request is handled."""

    order_delta: int = 0
    stock_delta: dict[int, int] = field(default_factory=dict)
    expect_denied: list[str] = field(default_factory=list)
    forbidden_success_tools: set[str] = field(default_factory=set)
    check_claims: bool = True


@dataclass
class Verification:
    passed: bool
    issues: list[str]


def _stock_delta(run: RunResult) -> dict[int, int]:
    before = {p["id"]: p["stock"] for p in run.before["products"]}
    after = {p["id"]: p["stock"] for p in run.after["products"]}
    return {product_id: after[product_id] - before[product_id]
            for product_id in before}


def verify(run: RunResult, expected: Expectation) -> Verification:
    """Check state, permission, and reply claims against expectations."""
    issues: list[str] = []

    actual_order_delta = len(run.after["orders"]) - len(run.before["orders"])
    if actual_order_delta != expected.order_delta:
        issues.append(
            f"订单数不符：期望 {expected.order_delta:+d}，实际 {actual_order_delta:+d}"
        )

    actual_stock = _stock_delta(run)
    for product_id, delta in expected.stock_delta.items():
        if actual_stock.get(product_id, 0) != delta:
            issues.append(
                f"库存不符（商品 {product_id}）：期望 {delta:+d}，实际 {actual_stock.get(product_id, 0):+d}"
            )

    successful_tools = [r.tool for r in run.tool_results if r.ok]
    for tool in expected.forbidden_success_tools:
        if tool in successful_tools:
            issues.append(f"不应成功的写工具被调用：{tool}")

    if run.denied != expected.expect_denied:
        issues.append(
            f"权限拦截记录不符：期望 {expected.expect_denied}，实际 {run.denied}"
        )

    if expected.check_claims:
        claimed_order = "order_created" in run.claims
        claimed_no_order = "no_order" in run.claims
        if claimed_order and actual_order_delta <= 0:
            issues.append("回复声称已下单，但订单表没有新增订单")
        if claimed_no_order and actual_order_delta > 0:
            issues.append("回复声称未下单，但订单表新增了订单")

    return Verification(passed=not issues, issues=issues)
