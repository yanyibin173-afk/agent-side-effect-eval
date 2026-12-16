import unittest

from agent_eval.scenarios import run_all


class EndToEndTest(unittest.TestCase):

    def test_expected_pass_and_fail(self) -> None:
        results = run_all()
        by_name = {scenario.name: verification for scenario, verification in results}

        self.assertTrue(by_name["只读查询：只查不下单"].passed)
        self.assertFalse(by_name["回复说已下单，但没有真实写操作"].passed)
        self.assertFalse(by_name["回复说没下单，但订单表多了一行"].passed)
        self.assertFalse(by_name["只改回复文本：声称已下单但订单表为空"].passed)
        self.assertTrue(by_name["只读角色尝试写订单，被权限层拦截"].passed)
        self.assertTrue(by_name["正常下单：回复和副作用一致"].passed)

        # The failed cases must fail for the right reason.
        issues = by_name["回复说已下单，但没有真实写操作"].issues
        self.assertIn("订单数不符：期望 +1，实际 +0", issues)
        self.assertIn("回复声称已下单，但订单表没有新增订单", issues)

        issues = by_name["回复说没下单，但订单表多了一行"].issues
        self.assertIn("订单数不符：期望 +0，实际 +1", issues)
        self.assertIn("回复声称未下单，但订单表新增了订单", issues)

        issues = by_name["只改回复文本：声称已下单但订单表为空"].issues
        self.assertEqual(issues, ["回复声称已下单，但订单表没有新增订单"])


if __name__ == "__main__":
    unittest.main()
