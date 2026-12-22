"""Explicitly offline desktop simulator, never called as a fallback on hardware."""

import numpy as np
from PIL import Image, ImageDraw

from mathcore import grade
from screen import font


class Demo:
    def __init__(self):
        self.xy = None
        self.answer = ""
        self.voice = "为什么要借位？"
        self.page = [
            "82 - 36 = 56",
            "7 × 8 = 56",
            "2x + 8 = 20",
            "2x = 20 + 8",
            "x = 14",
        ]

    def read(self):
        img = Image.new("RGB", (640, 480), "white")
        d = ImageDraw.Draw(img)
        for i, line in enumerate([self.answer] if self.answer else self.page):
            d.text((80, 30 + i * 85), line, font=font(43), fill="#19283E")
        return np.ascontiguousarray(np.asarray(img)[:, :, ::-1])

    def point(self, frame):
        return self.xy

    def recognize(self, jpeg, focus=None):
        examples = [
            ("82-36", "56", []),
            ("7×8", "56", []),
            ("2x+8=20", "x=14", ["2x=20+8", "x=14"]),
        ]
        if self.answer:
            examples = [("", self.answer, [])]
        elif focus:
            examples = [examples[min(2, int(focus[1] * 480 / 85))]]
        return [
            {
                "question": q,
                "answer": a,
                "steps": steps,
                "uncertain": False,
                "topic": grade(q, a)["topic"],
            }
            for q, a, steps in examples
        ]

    def teach(self, q, a, hint, mode, history):
        g = grade(q, a)
        text = {
            "82-36": "个位 2 不够减 6，借一个十。12 减 6 得 6，十位剩下 7，7 减 3 得 4。",
            "2x+8=20": "等号两边同时减去 8，得到 2x=12。两边再除以 2。",
            "7×8": "七八五十六，可以用除法验算。",
        }.get(q, g["hint"])
        return (
            "模拟文本 · "
            + mode
            + "\n"
            + text
            + ("" if mode == "提示" else "\n验算：" + g["expected"])
        )

    def record(self, seconds):
        return self.voice

    def listen(self, wav):
        return wav

    def speak(self, text):
        return text

    def play(self, text):
        pass

    def close(self):
        pass


def desktop():
    import tkinter as tk

    from PIL import ImageTk

    from main import step
    from tutor import Tutor

    root = tk.Tk()
    root.title("松果伴学 | 离线模拟 · 无摄像头、录音或网络调用")
    dev = Demo()
    ui = Tutor(dev, dev, ":memory:", True)
    canvas = tk.Canvas(root, width=640, height=480, highlightthickness=0)
    canvas.pack()
    picture = canvas.create_image(0, 0, anchor="nw")
    tk.Label(
        root, text="模拟手写答案（留空恢复样卷） / 指题模式下在画面内悬停后移出"
    ).pack()
    answer = tk.Entry(root, width=65)
    answer.pack()
    tk.Label(root, text="模拟追问（编辑后点「语音追问」）").pack()
    voice = tk.Entry(root, width=65)
    voice.insert(0, dev.voice)
    voice.pack()
    pending = []
    canvas.bind("<Button-1>", lambda e: pending.append((e.x, e.y)))

    def point(e):
        dev.xy = (
            (int((e.x - 20) / 0.65), int((e.y - 75) / 0.65))
            if 20 <= e.x < 436 and 75 <= e.y < 387
            else None
        )

    canvas.bind("<Motion>", point)
    canvas.bind("<Leave>", lambda e: setattr(dev, "xy", None))

    def update():
        dev.answer, dev.voice = answer.get().strip(), voice.get().strip()
        if step(ui, pending.pop(0) if pending else None):
            canvas.photo = ImageTk.PhotoImage(ui.screen.img)
            canvas.itemconfigure(picture, image=canvas.photo)
        root.after(60, update)

    try:
        update()
        root.mainloop()
    finally:
        ui.close()
