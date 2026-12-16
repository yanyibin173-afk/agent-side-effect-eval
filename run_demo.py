from agent_eval.scenarios import run_all


def main() -> None:
    for scenario, verification in run_all():
        status = "PASS" if verification.passed else "FAIL"
        print(f"[{status}] {scenario.name}")
        for issue in verification.issues:
            print(f"       - {issue}")


if __name__ == "__main__":
    main()
