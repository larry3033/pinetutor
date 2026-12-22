import unittest

import numpy as np

from learning import Motion, Pointer
from main import step
from mathcore import grade
from simulate import Demo
from tutor import Tutor


class Flow(unittest.TestCase):
    def setUp(self):
        self.dev = Demo()
        self.u = Tutor(self.dev, self.dev, ":memory:", True)
        self.addCleanup(self.u.close)
        step(self.u, None)

    def tap(self, x, y):
        u = self.u
        step(u, (x, y))
        for _ in range(6):
            if not u.job:
                break
            u.job[1].result(2)
            step(u, None)
        self.assertIsNone(u.error)
        self.assertIsNone(u.job)
        self.assertEqual(u.screen.array().shape, (480, 640, 3))
        return u.page

    def test_paper_to_retry(self):
        self.assertEqual(self.tap(420, 140), "camera")
        self.assertEqual(self.tap(490, 432), "review")
        self.assertEqual(self.tap(510, 432), "results")
        self.assertEqual(self.u.book.today(), (3, 1))
        self.assertEqual(self.tap(300, 260), "detail")
        self.assertEqual(self.u.item["error_line"], 1)
        self.assertEqual(self.tap(220, 353), "teach")
        self.assertEqual(self.tap(530, 354), "teach")
        self.assertEqual(len(self.u.history), 4)
        self.assertEqual(self.tap(90, 350), "detail")
        self.dev.answer = "x=6"
        self.assertEqual(self.tap(320, 430), "camera")
        self.tap(500, 430)
        self.assertEqual(self.tap(500, 430), "detail")
        self.assertTrue(self.u.item["correct"])
        self.tap(60, 30)
        self.assertEqual(self.tap(430, 300), "mistakes")
        self.assertEqual(len(self.u.errors), 2)
        self.tap(100, 110)
        self.assertEqual(self.tap(490, 430), "practice")
        self.assertEqual(self.u.item["topic"], "一元一次方程")

    def test_focus_and_practice(self):
        self.tap(80, 140)
        self.tap(100, 162)
        self.tap(500, 435)
        self.assertEqual(self.u.item["question"], "7×8")
        self.assertEqual(self.u.book.today(), (0, 0))
        self.tap(60, 30)
        self.tap(80, 300)
        self.tap(95, 105)
        self.dev.answer = grade(self.u.target, "")["expected"]
        self.tap(480, 435)
        self.tap(500, 435)
        self.tap(500, 435)
        self.assertEqual(self.u.level, 2)
        self.tap(60, 30)
        self.assertEqual(self.tap(553, 40), "stats")
        self.assertEqual(self.u.book.stats(), [("进位加法", 1, 1)])

    def test_uncertain_and_mismatch(self):
        r = {"question": "4+6", "answer": "2", "steps": [], "uncertain": True}
        self.assertIsNone(self.u.book.check([r])[0]["correct"])
        self.assertEqual(self.u.book.today(), (0, 0))
        self.u.capture("练习", "2+3")
        with self.assertRaises(ValueError):
            self.u.review([r])

    def test_triggers(self):
        p = Pointer()
        for xy, t in [((10, 25), 0), ((12, 26), 1.3), ((180, 220), 1.5), (None, 1.7)]:
            self.assertIsNone(p.update(xy, t))
        self.assertEqual(p.update(None, 2.5), (12, 26))
        m = Motion()
        a = np.zeros((480, 640, 3), np.uint8)
        self.assertFalse(m.update(a, 0))
        self.assertFalse(m.update(a, 4))
        a[20:140, 50:155] = 255
        self.assertFalse(m.update(a, 5))
        self.assertTrue(m.update(a, 7.1))
