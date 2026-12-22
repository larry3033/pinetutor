import time
from concurrent.futures import ThreadPoolExecutor

import cv2
from PIL import Image

from learning import Book, Motion, Pointer
from mathcore import TOPICS, generate, grade
from screen import AMBER, GRAY, INK, MINT, ROSE, TEAL, WHITE, Screen, lines


class Tutor:
    def __init__(self, device, cloud, path, demo=False):
        self.device, self.ai, self.demo = device, cloud, demo
        self.book = Book(path)
        self.worker = ThreadPoolExecutor(1)
        self.job = self.error = self.frame = None
        self.dirty = True
        self.quit_requested = False
        self.home()

    def close(self):
        self.worker.shutdown(wait=True)
        self.book.db.close()
        self.device.close()

    def go(self, page, n=0):
        self.page, self.n, self.dirty = page, n, True

    def home(self):
        self.history = []
        self.before_chat = "detail"
        self.level = 1
        self.target = ""
        self.go("home")

    def run(self, label, fn, done):
        if not self.job:
            self.job = (label, self.worker.submit(fn), done)
            self.dirty = True

    def tick(self):
        if self.job and self.job[1].done():
            _, future, done = self.job
            self.job = None
            self.dirty = True
            done(future.result())
        if self.page != "camera" or self.job or self.error:
            return
        self.frame = self.device.read()
        self.dirty = True
        now = time.monotonic()
        if self.trigger == "自动" and self.motion.update(self.frame, now):
            self.snap()
        elif self.trigger == "指题":
            try:
                self.dot = self.device.point(self.frame)
            except Exception:
                self.trigger = "手动"
                raise
            focus = self.pointer.update(self.dot, now)
            if focus:
                self.snap(focus)

    def capture(self, mode, target=""):
        self.mode, self.target = mode, target
        self.frame = None
        self.set_trigger("手动")
        self.go("camera")

    def set_trigger(self, trigger):
        self.trigger = trigger
        self.motion, self.pointer, self.dot = Motion(), Pointer(), None

    def snap(self, focus=None):
        if self.frame is None:
            return
        self.set_trigger("手动")
        ok, data = cv2.imencode(".jpg", self.frame, [cv2.IMWRITE_JPEG_QUALITY, 94])
        if not ok:
            raise ValueError("照片编码失败，请重拍")
        xy = (focus[0] / 640, focus[1] / 480) if focus else None
        self.run("正在读题", lambda: self.ai.recognize(data.tobytes(), xy), self.review)

    def review(self, rows):
        if not rows:
            raise ValueError("没有看清题目，请靠近并重拍。")
        if not self.target and not any(r["question"] for r in rows):
            raise ValueError("只看到答案，请把题目也放入画面。")
        if self.target:
            if len(rows) != 1:
                raise ValueError("请只拍本题的答案，遮住其它题。")
            r = rows[0]
            if not r["answer"]:
                raise ValueError("未识别到答案。只写最后的数字或 x=数值。")
            if r["question"]:

                def norm(q):
                    return q.translate(str.maketrans("×÷−＝", "*/-=", " ?？")).rstrip(
                        "="
                    )

                if norm(r["question"]) != norm(self.target):
                    raise ValueError("题目和屏幕不同，请只拍答案。")
            r["question"] = self.target
        self.rows = rows
        self.go("review")

    def accept(self):
        if self.mode == "讲题":
            self.results = self.rows
        else:
            self.results = self.book.check(self.rows)
            if self.target and self.results[0]["correct"] is not None:
                self.level = max(
                    1, min(3, self.level + (1 if self.results[0]["correct"] else -1))
                )
        self.go("results")
        if len(self.results) == 1:
            self.detail(self.results[0])

    def detail(self, item):
        self.item, self.history = item, []
        self.before_chat = "detail"
        self.parent = (self.page, self.n)
        self.go("detail")

    def practice(self, topic):
        if topic not in TOPICS:
            self.go("topics")
            return
        last = self.target or getattr(self, "item", {}).get("question")
        for _ in range(8):
            q = generate(topic, self.level)
            if q != last:
                break
        self.target = q
        self.item = {"question": q, "answer": "", "topic": topic, "steps": []}
        self.before_chat = "practice"
        self.history = []
        self.go("practice")

    def teach(self, mode):
        r = self.item
        hint = r.get("hint", "")
        if r.get("expected"):
            hint += " 本地验算结果：" + r["expected"]
        if r["steps"]:
            hint += " 学生书写过程：" + "；".join(r["steps"])
        if mode == "语音":
            if not self.demo and not (self.ai.asr_base and self.ai.asr_model):
                raise ValueError("请先配置语音转写服务，未开始录音。仍可点分步讲解。")
            self.run(
                "正在听 · 请在 6 秒内说完",
                lambda: self.ai.listen(self.device.record(6)),
                self.ask,
            )
        else:
            self.run(
                "正在组织讲解",
                lambda: self.ai.teach(
                    r["question"], r["answer"], hint, mode, self.history[-8:]
                ),
                lambda msg: self.answer(mode, msg),
            )

    def ask(self, text):
        if not text.strip():
            raise ValueError("未听清，请重试")
        self.teach("追问：" + text)

    def answer(self, mode, msg):
        self.history.extend(
            [{"role": "user", "content": mode}, {"role": "assistant", "content": msg}]
        )
        self.speech = msg
        self.go("teach")
        self.play()

    def play(self):
        self.run(
            "语音合成与播放",
            lambda: self.device.play(self.ai.speak(self.speech)),
            lambda _: None,
        )

    def similar(self):
        r = self.item
        topic = r.get("topic")
        if topic not in TOPICS:
            result = grade(r["question"], r["answer"])
            topic = result["topic"] if result["expected"] else None
        self.practice(topic)

    def render(self):
        s = Screen()
        if self.page == "home":
            s.text(24, 43, "松果伴学", 33)
            s.text(177, 47, "PINE / TUTOR", 17, TEAL)
            s.button(475, 17, 145, 54, "学习统计", lambda: self.go("stats"), MINT)
            cards = [
                ("拍照讲题", "思路与语音追问", lambda: self.capture("讲题"), TEAL),
                ("作业批改", "找出第一处错误", lambda: self.capture("批改"), AMBER),
                ("专项练习", "选知识点 · 纸上答", lambda: self.go("topics"), MINT),
                ("错题巩固", "重做与同类练习", self.mistakes, WHITE),
            ]
            for i, (title, sub, fn, bg) in enumerate(cards):
                x, y = 20 + 305 * (i % 2), 90 + 156 * (i // 2)
                s.button(x, y, 295, 146, "", fn, bg)
                c = WHITE if i == 0 else INK
                s.text(x + 22, y + 52, title, 31, c)
                s.text(x + 22, y + 103, sub, 20, c)
                s.text(x + 240, y + 33, "0" + str(i + 1), 17, c)
            total, right = self.book.today()
            s.text(25, 438, f"今日已判 {total} 题   /   正确 {right} 题", 21)
            if self.demo:
                s.text(445, 438, "离线模拟", 20, TEAL)
            else:
                s.button(464, 409, 156, 58, "退出应用", self.quit_app, WHITE)
        else:
            s.button(16, 10, 100, 52, "首页", self.home, MINT)
            titles = {
                "camera": "取景",
                "review": "核对识别",
                "results": "批改结果"
                if getattr(self, "mode", "") != "讲题"
                else "选择题目",
                "detail": "题目详情",
                "topics": "选择知识点",
                "stats": "学习统计 · 累计",
                "mistakes": "最近错题",
                "teach": "讲解与追问",
                "practice": "专项练习",
            }
            s.text(138, 35, titles[self.page], 26)
            if self.demo:
                s.text(500, 35, "离线模拟", 19, TEAL)
            getattr(self, "view_" + self.page)(s)
        if self.job:
            s.box(15, 401, 610, 66, TEAL)
            s.text(320, 434, self.job[0] + " …", 23, WHITE, 570, True)
        if self.error:
            s.box(14, 104, 612, 360, ROSE)
            s.text(35, 145, "需要确认", 28)
            for i, t in enumerate(lines(self.error)[:6]):
                s.text(35, 190 + i * 32, t)
            s.row([("首页", self.home, WHITE), ("知道了", lambda: None, TEAL)])
            s.hits = s.hits[-2:]
        return s

    def mistakes(self):
        self.errors = self.book.mistakes()
        self.go("mistakes")

    def view_camera(self, s):
        if self.frame is not None:
            s.img.paste(
                Image.fromarray(cv2.resize(self.frame, (416, 312))[:, :, ::-1]),
                (20, 75),
            )
            if self.dot:
                x, y = self.dot
                s.d.ellipse(
                    (12 + x * 0.65, 67 + y * 0.65, 28 + x * 0.65, 83 + y * 0.65),
                    outline="#FF6622",
                    width=4,
                )
        for i, name in enumerate(["手动", "自动", "指题"]):
            s.button(
                452,
                76 + i * 68,
                166,
                57,
                name,
                lambda k=name: self.set_trigger(k),
                TEAL if name == self.trigger else WHITE,
            )
        msg = {
            "手动": "点画面选题\n或整页拍摄",
            "自动": "写完请移手\n静止两秒拍",
            "指题": "指住后移手" if self.pointer.locked else "指尖停留\n约 1.2 秒",
        }[self.trigger]
        for i, t in enumerate(msg.splitlines() + ["上传整帧"]):
            s.text(460, 300 + i * 32, t, 20, GRAY)
        s.text(22, 433, self.target or "请避开姓名、脸部等隐私", 22, INK, 380)
        s.button(414, 402, 206, 62, "拍摄并识别", self.snap, TEAL)

    def pager(self, s, count, extra=()):
        items = []
        if self.n > 0:
            items.append(("上一页", lambda: self.go(self.page, self.n - 1), WHITE))
        if self.n + 1 < count:
            items.append(("下一页", lambda: self.go(self.page, self.n + 1), WHITE))
        if items or extra:
            s.row(items + list(extra))

    def listing(self, s, rows, action=None):
        if not rows:
            s.text(320, 225, "还没有记录，先来练一题吧。", 25, GRAY, 560, True)
        for i, (label, bg) in enumerate(rows[self.n * 4 : self.n * 4 + 4]):
            s.button(
                20,
                76 + 79 * i,
                600,
                69,
                label,
                lambda j=self.n * 4 + i: action(j) if action else None,
                bg,
            )
        self.pager(s, (len(rows) + 3) // 4)

    def view_topics(self, s):
        self.listing(
            s, [(t, WHITE) for t in TOPICS], lambda j: self.practice(TOPICS[j])
        )

    def view_stats(self, s):
        self.listing(
            s,
            [
                (f"{t}    {r}/{n} 正确    {r / n:.0%}", MINT)
                for t, n, r in self.book.stats()
            ],
        )

    def view_mistakes(self, s):
        self.listing(
            s,
            [
                (r["question"] + "    当时写：" + r["answer"], WHITE)
                for r in self.errors
            ],
            lambda j: self.detail(self.errors[j]),
        )

    def view_review(self, s):
        text = []
        for i, r in enumerate(self.rows, 1):
            text.extend(
                lines(
                    f"{i}. {'[不清晰] ' if r.get('uncertain') else ''}{r['question']}   作答：{r['answer'] or '—'}"
                )
            )
            for step in r["steps"]:
                text.extend(lines("    " + step))
        self.paragraph(s, text)
        extra = [("重拍", lambda: self.capture(self.mode, self.target), AMBER)]
        if (self.n + 1) * 8 >= len(text):
            extra.append(("确认", self.accept, TEAL))
        self.pager(s, (len(text) + 7) // 8, extra)

    def view_results(self, s):
        labels = {True: ("正确", MINT), False: ("有误", ROSE), None: ("待确认", AMBER)}
        rows = []
        for r in self.results:
            status, bg = labels[r.get("correct")] if "correct" in r else ("讲解", WHITE)
            rows.append((status + "    " + r["question"] + "   " + r["answer"], bg))
        self.listing(s, rows, lambda j: self.detail(self.results[j]))

    def view_practice(self, s):
        s.text(25, 104, self.item["topic"] + f"   /   难度 {self.level}", 23, TEAL)
        s.box(20, 150, 600, 155, WHITE)
        s.text(320, 225, self.target, 40, INK, 565, True)
        s.text(320, 350, "纸上只写本题答案，方程请写 x = 数值", 23, GRAY, 590, True)
        s.row(
            [
                ("提示", lambda: self.teach("提示"), WHITE),
                ("换题", self.similar, MINT),
                ("去作答", lambda: self.capture("练习", self.target), TEAL),
            ]
        )

    def paragraph(self, s, text):
        s.box(20, 72, 600, 316, WHITE)
        for i, t in enumerate(text[self.n * 8 : self.n * 8 + 8]):
            s.text(40, 99 + i * 37, t, 24, INK, 560)

    def view_detail(self, s):
        r = self.item
        verdict = {True: "回答正确", False: "请再检查", None: "暂不判分"}[
            r.get("correct")
        ]
        s.text(23, 99, verdict + "  /  " + r.get("topic", ""), 22, TEAL)
        body = lines(r["question"] + "    作答：" + (r["answer"] or "—"))
        if r.get("error_line"):
            k = r["error_line"]
            if 1 <= k <= len(r["steps"]):
                body += lines(f"第 {k} 行：" + r["steps"][k - 1])
        body += lines(r.get("hint", ""))
        for i, t in enumerate(body[:5]):
            s.text(26, 144 + i * 33, t, 23, INK, 590)
        s.row(
            [
                ("提示", lambda: self.teach("提示"), WHITE),
                ("分步讲解", lambda: self.teach("讲解"), TEAL),
                ("错因", lambda: self.teach("错因"), MINT),
                ("语音追问", lambda: self.teach("语音"), WHITE),
            ],
            326,
            60,
        )
        s.row(
            [
                ("列表", lambda: self.go(*self.parent), WHITE),
                ("重新作答", lambda: self.capture("练习", r["question"]), AMBER),
                ("同类题", self.similar, MINT),
            ]
        )

    def view_teach(self, s):
        text = lines(self.speech)
        for i, t in enumerate(text[self.n * 6 : self.n * 6 + 6]):
            s.text(28, 95 + i * 37, t)
        s.row(
            [
                ("返回", lambda: self.go(self.before_chat), WHITE),
                ("重听", self.play, MINT),
                ("换种方法", lambda: self.teach("换种方法"), WHITE),
                ("语音追问", lambda: self.teach("语音"), TEAL),
            ],
            322,
            62,
        )
        self.pager(s, (len(text) + 5) // 6, [("同类题", self.similar, AMBER)])

    def quit_app(self):
        self.quit_requested = True

    def tap(self, s, x, y):
        if self.job:
            return
        if self.error:
            if y < 402 or y >= 464:
                return
            self.error = None
        elif self.page == "camera" and 20 <= x < 436 and 75 <= y < 387:
            self.snap(((x - 20) / 0.65, (y - 75) / 0.65))
            return
        elif self.page in ("practice", "detail"):
            self.before_chat = self.page
        s.click(x, y)
        self.dirty = True
