from hstest import StageTest, CheckResult, TestedProgram, dynamic_test


class QdrantCollectionTest(StageTest):
    @dynamic_test(time_limit=120_000)
    def test_output_list(self):
        program = TestedProgram()
        output = program.start().strip()

        expected_list = [
            "2207.06904",
            "2203.14263",
            "2112.12748",
            "1811.09699",
            "2204.13154",
        ]

        try:
            actual_list = eval(output)
        except Exception:
            return CheckResult.wrong("Could not parse the program output as a list.")

        if not isinstance(actual_list, list):
            return CheckResult.wrong("The program output is not a list.")

        if len(set(expected_list).intersection(set(actual_list))) < 2:
            return CheckResult.wrong(
                f"The output list does not match at least two expected elements from the list.\nExpected: {expected_list}\nGot: {actual_list}"
            )

        # All checks passed
        return CheckResult.correct()