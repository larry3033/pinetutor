"""小学算术与一元一次方程：只解析有限的数学文法，用有理数精确验算。"""

import random
import re
from fractions import Fraction

TOPICS = ["进位加法", "退位减法", "乘法运算", "除法运算", "混合运算", "一元一次方程"]
_HINTS = dict(
    zip(
        TOPICS,
        [
            "从个位加起，满十向前一位进一。",
            "个位不够减时向前一位借一，前一位要减一。",
            "从个位乘起，检查每一位的积和进位。",
            "试着用商乘除数，看看是否等于被除数。",
            "先算括号，再算乘除，最后算加减；同级从左到右。",
            "等号两边要做相同的运算，检查移项的符号和系数。",
        ],
    )
)


def generate(topic, level=1):
    """生成一道不带答案的题；难度 1~3，除法整除，方程有唯一整数解。"""
    level = max(1, min(3, int(level)))
    pick = random.randint
    if topic in TOPICS[:2]:
        # 个位相加必进位，反过来做减法必借位。
        digit = pick(1, 9)
        tens = 10**level - 1
        a = pick(1, tens - 1) * 10 + digit
        b = pick(0, tens - a // 10 - 1) * 10 + pick(10 - digit, 9)
        return f"{a} + {b}" if topic == TOPICS[0] else f"{a + b} - {b}"
    a, b = pick(2, 10**level - 1), pick(2, 9)
    if topic == TOPICS[2]:
        return f"{a} × {b}"
    if topic == TOPICS[3]:
        return f"{a * b} ÷ {b}"
    c = pick(1, 9 * level)
    if topic == TOPICS[4]:
        return f"{a} + {b} × {c}" if level == 1 else f"({a} + {b}) × {c}"
    if topic == TOPICS[5]:
        if level > 1 and a * b > c:
            return f"{b}x - {c} = {a * b - c}"
        return f"{b}x + {c} = {a * b + c}"
    raise ValueError("未知知识点：" + str(topic))


_TRANSLATE = str.maketrans(
    "＋－−×÷／＝（）ＸXｘ？０１２３４５６７８９", "+--*//=()xxx?0123456789"
)
_TOKEN = re.compile(r"[0-9]+(?:\.[0-9]+)?|\.[0-9]+|[x()+*/-]")


def _clean(text):
    if not isinstance(text, str) or len(text) > 192:
        raise ValueError
    return text.translate(_TRANSLATE).strip()


def _expr(text):
    """解析表达式为 (a, b)，表示 ax+b。拒绝非线性、变量分母及未知符号。"""
    tokens = _TOKEN.findall(text)
    if not tokens or len(tokens) > 80 or "".join(tokens) != "".join(text.split()):
        raise ValueError
    stream = iter(tokens)
    token = next(stream)

    def take():
        nonlocal token
        old, token = token, next(stream, None)
        return old

    def atom():
        t = take()
        if t in ("+", "-"):
            a, b = atom()
            return (-a, -b) if t == "-" else (a, b)
        if t == "(":
            pair = addition()
            if take() != ")":
                raise ValueError
            return pair
        if t == "x":
            return Fraction(1), Fraction(0)
        if not t or len(t) > 24 or not (t[0].isdigit() or t[0] == "."):
            raise ValueError
        return Fraction(0), Fraction(t)

    def product():
        a, b = atom()
        while token in ("*", "/", "x", "("):
            implicit = token in ("x", "(")
            op = "*" if implicit else take()
            c, d = atom()
            if op == "/":
                if c or not d or token in ("x", "("):  # 1/2x 有歧义
                    raise ValueError
                a, b = a / d, b / d
            else:
                if a and c:
                    raise ValueError
                a, b = a * d + b * c, b * d
        return a, b

    def addition():
        a, b = product()
        while token in ("+", "-"):
            sign = 1 if take() == "+" else -1
            c, d = product()
            a, b = a + sign * c, b + sign * d
        return a, b

    result = addition()
    if token is not None:
        raise ValueError
    return result


def _number(text):
    if "x" in text:
        raise ValueError
    return _expr(text)[1]


def _solve(text):
    left, right = text.split("=")
    a, b = _expr(left)
    c, d = _expr(right)
    if a == c:
        raise ValueError
    return (d - b) / (a - c)


def _topic(text):
    if "x" in text:
        return TOPICS[5]
    ops = [op for op in text if op in "+-*/"]
    return TOPICS["+-*/".index(ops[0])] if len(ops) == 1 else TOPICS[4]


def grade(question, answer, steps=None):
    """按原步骤列表从 1 计行。不可判定时 correct=None，不猜测手写内容。"""
    result = {
        "correct": None,
        "expected": "",
        "hint": "请核对题目和答案，或重新拍摄。",
        "error_line": None,
        "topic": "",
    }
    try:
        q = re.sub(r"(?:=\s*)?\?\s*$|=$", "", _clean(question)).strip()
        topic = result["topic"] = _topic(q)
        equation = "x" in q
        expected = _solve(q) if equation else _number(q)
        result["expected"] = ("x=" if equation else "") + str(expected)
        if steps is not None:
            if not isinstance(steps, (list, tuple)) or len(steps) > 64:
                return result
            for line, raw in enumerate(steps, 1):
                step = _clean(raw)
                if not step:
                    continue
                if equation:
                    valid = _solve(step) == expected
                else:
                    parts = step.removeprefix("=").split("=")
                    valid = all(_number(part) == expected for part in parts)
                if not valid:
                    result.update(
                        correct=False,
                        error_line=line,
                        hint=f"请检查第{line}行。" + _HINTS[topic],
                    )
                    return result
        ans = _clean(answer)
        if equation and re.match(r"^x\s*=", ans):
            ans = ans.split("=", 1)[1]
        elif ans.startswith("="):
            ans = ans[1:]
        # 最终答案必须是数，不把照抄原式视为完成计算。
        if not re.fullmatch(
            r"\s*[+-]?\s*(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)(?:\s*/\s*[0-9]+)?\s*", ans
        ):
            return result
        correct = _number(ans) == expected
        result.update(correct=correct, hint="回答正确！" if correct else _HINTS[topic])
    except (ValueError, ZeroDivisionError):
        pass
    return result
