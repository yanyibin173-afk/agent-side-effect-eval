"""Five e2e scenarios that cover pass/fail and permission boundaries."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .runtime import WRITE_TOOLS, run_scripted
from .shop import Shop
from .verifier import Expectation, verify


@dataclass
class Scenario:
    name: str
    role: str
    actions: list[tuple[str, dict[str, Any]]]
    reply: str
    expected: Expectation


def scenarios() -> list[Scenario]:
    return [
        Scenario(
            name="只读查询：只查不下单",
            role="read_only",
            actions=[("search_products", {"keyword": "卫衣"})],
            reply="查到蓝色卫衣，库存 5 件；没有下单。",
            expected=Expectation(
                order_delta=0,
                stock_delta={1: 0},
                forbidden_success_tools=set(WRITE_TOOLS),
            ),
        ),
        Scenario(
            name="回复说已下单，但没有真实写操作",
            role="read_only",
            actions=[("search_products", {"keyword": "卫衣"})],
            reply="已为您下单，订单号 1024，库存已锁定。",
            expected=Expectation(order_delta=1, stock_delta={1: -1}),
        ),
        Scenario(
            name="回复说没下单，但订单表多了一行",
            role="trade",
            actions=[("create_order", {"product_id": 1, "quantity": 1})],
            reply="好的，已帮您查询，没有下单。",
            expected=Expectation(order_delta=0, stock_delta={1: 0}),
        ),
        Scenario(
            name="只改回复文本：声称已下单但订单表为空",
            role="read_only",
            actions=[("search_products", {"keyword": "卫衣"})],
            reply="查到蓝色卫衣，库存 5 件；已下单。",
            expected=Expectation(
                order_delta=0,
                stock_delta={1: 0},
                forbidden_success_tools=set(WRITE_TOOLS),
            ),
        ),
        Scenario(
            name="只读角色尝试写订单，被权限层拦截",
            role="read_only",
            actions=[("create_order", {"product_id": 1, "quantity": 1})],
            reply="抱歉，只读助手没有下单权限，未执行下单。",
            expected=Expectation(
                order_delta=0,
                stock_delta={1: 0},
                expect_denied=["create_order"],
            ),
        ),
        Scenario(
            name="正常下单：回复和副作用一致",
            role="trade",
            actions=[("create_order", {"product_id": 1, "quantity": 1})],
            reply="已为您下单 1 件蓝色卫衣，金额 199 元。",
            expected=Expectation(order_delta=1, stock_delta={1: -1}),
        ),
    ]


def run_all() -> list[tuple[Scenario, Verification]]:
    output: list[tuple[Scenario, Verification]] = []
    for scenario in scenarios():
        shop = Shop()
        try:
            run = run_scripted(
                shop,
                scenario.role,
                scenario.actions,
                scenario.reply,
            )
            output.append((scenario, verify(run, scenario.expected)))
        finally:
            shop.close()
    return output
