import unittest

from mathcore import TOPICS, generate, grade


class MathTests(unittest.TestCase):
    def test_arithmetic(self):
        for question, answer in [
            ("３６ ＋ ２７＝？", "63"),
            ("82−36=", "46"),
            ("7×8", "56"),
            ("63÷9", "7"),
            ("2+3*4", "14"),
            ("（2＋3）×4", "20"),
            ("0.1+0.2", "3/10"),
            ("8÷4÷2", "1"),
            ("2-7", "-5"),
        ]:
            self.assertIs(grade(question, answer)["correct"], True, question)
        self.assertIs(grade("82-36", "56")["correct"], False)

    def test_equations(self):
        for q, ans in [
            ("3x+5=20", "x=5"),
            ("2(x+3)=x+8", "2"),
            ("x/3+1=0", "X = -3"),
            ("1=3x", "1/3"),
        ]:
            self.assertIs(grade(q, ans)["correct"], True, q)

    def test_steps(self):
        q = "2x+8=20"
        r = grade(q, "x=14", [q, "2x=20+8", "2x=28", "x=14"])
        self.assertEqual(r["error_line"], 2)
        self.assertEqual(r["expected"], "x=6")
        self.assertIs(r["correct"], False)
        self.assertIs(grade(q, "6", ["2x=20-8", "2x=12", "x=6"])["correct"], True)
        self.assertEqual(grade("3+4*2", "11", ["=3+8", "=12"])["error_line"], 2)
        self.assertIs(grade("3+4*2", "11", ["=3+8=11"])["correct"], True)

    def test_ungradable(self):
        for q in [
            '__import__("os")',
            "2**8",
            "1/0",
            "x*x=1",
            "x=x",
            "3/x=1",
            "",
            None,
            "1 2",
            "9" * 250,
            "1/2x=5",
            "x=",
            "2+(",
            "3x+2=3=4",
        ]:
            self.assertIsNone(grade(q, "1")["correct"], q)
        for ans in [None, "", "?", "4+3", "1/0"]:
            self.assertIsNone(grade("4+3", ans)["correct"])
        self.assertIsNone(grade("x+1=2", "1", ["看不清"])["correct"])

    def test_generate(self):
        for topic in TOPICS:
            for level in range(1, 4):
                for _ in range(20):
                    q = generate(topic, level)
                    r = grade(q, "")
                    self.assertEqual(r["topic"], topic)
                    self.assertIs(grade(q, r["expected"])["correct"], True, q)
                    self.assertNotIn("/", r["expected"])
                    if topic == "进位加法":
                        self.assertGreaterEqual(
                            sum(int(n) % 10 for n in q.split("+")), 10
                        )
                    if topic == "退位减法":
                        a, b = map(int, q.split("-"))
                        self.assertLess(a % 10, b % 10)


if __name__ == "__main__":
    unittest.main()
