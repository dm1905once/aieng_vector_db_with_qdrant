from hstest import StageTest, CheckResult, TestedProgram, dynamic_test

class  QdrantCollectionTest(StageTest):
    @dynamic_test(time_limit=120_000)
    def test_output_list(self):
        program = TestedProgram()
        output = program.start().strip()

        expected_list = ['1311.5068', '2005.09048', '1210.6292', '1402.4322', '1404.4655']
      

        try:
            actual_list = eval(output)
        except Exception:
            return CheckResult.wrong("Could not parse the program output as a list.")

        if not isinstance(actual_list, list):
            return CheckResult.wrong("The program output is not a list.")

        if actual_list != expected_list:
            return CheckResult.wrong(f"The output list does not match the expected list.\nExpected: {expected_list}\nGot: {actual_list}")

        # All checks passed
        return CheckResult.correct()