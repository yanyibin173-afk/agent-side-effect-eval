import unittest

from agent_eval.claims import extract_claims


class ClaimExtractionTest(unittest.TestCase):

    def test_negated_order(self) -> None:
        for reply in ("没有下单", "没下单", "未下单", "未执行下单",
                      "没有下单权限", "无法下单"):
            self.assertIn("no_order", extract_claims(reply), reply)

    def test_created_order(self) -> None:
        for reply in ("已下单", "已为您下单", "已经下单",
                      "下单成功", "订单已创建"):
            self.assertIn("order_created", extract_claims(reply), reply)


if __name__ == "__main__":
    unittest.main()
