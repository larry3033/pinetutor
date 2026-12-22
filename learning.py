"""Local records and camera events. No frames or audio are persisted."""

import json
import math
import sqlite3

import cv2
import numpy as np

from mathcore import grade


class Book:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute("""CREATE TABLE IF NOT EXISTS attempts(
            id INTEGER PRIMARY KEY, day TEXT DEFAULT (date('now','localtime')),
            topic TEXT, ok INTEGER, details TEXT)""")

    def check(self, rows):
        results = []
        with self.db:
            for r in rows:
                g = grade(r["question"], r["answer"], r["steps"])
                item = {**r, **g}
                if r.get("uncertain"):
                    item.update(
                        correct=None,
                        hint="字迹不清，请重拍。",
                        error_line=None,
                        expected="",
                    )
                if item["correct"] is not None:
                    self.db.execute(
                        "INSERT INTO attempts(topic,ok,details) VALUES(?,?,?)",
                        (
                            item["topic"],
                            int(item["correct"]),
                            json.dumps(item, ensure_ascii=False),
                        ),
                    )
                results.append(item)
        return results

    def mistakes(self):
        return [
            json.loads(x[0])
            for x in self.db.execute(
                "SELECT details FROM attempts WHERE ok=0 ORDER BY id DESC LIMIT 100"
            )
        ]

    def stats(self):
        return self.db.execute(
            "SELECT topic,count(*),sum(ok) FROM attempts GROUP BY topic ORDER BY count(*) DESC"
        ).fetchall()

    def today(self):
        return self.db.execute(
            "SELECT count(*),coalesce(sum(ok),0) FROM attempts WHERE day=date('now','localtime')"
        ).fetchone()


class Motion:
    """Require motion, then quiet and a residual change vs the blank reference."""

    def __init__(self):
        self.base = self.prev = self.last = None

    def update(self, bgr, now):
        small = cv2.resize(bgr, (160, 120), interpolation=cv2.INTER_AREA)
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        if self.prev is None:
            self.base = self.prev = gray
            return False
        change = np.mean(cv2.absdiff(gray, self.prev) > 24)
        self.prev = gray
        if change > 0.008:
            self.last = now
        return (
            self.last is not None
            and now - self.last >= 2
            and np.mean(cv2.absdiff(gray, self.base) > 32) > 0.0007
        )


class Pointer:
    def __init__(self):
        self.origin = self.locked = self.gone = None

    def update(self, xy, now):
        if xy is not None:
            self.gone = None
            if self.locked:
                return None  # Maintain the selected location while the hand withdraws.
            if not self.origin or math.dist(xy, self.origin) > 24:
                self.origin, self.start, self.locked = xy, now, None
            elif now - self.start >= 1.2:
                self.locked = xy
        elif not self.locked:
            self.origin = None
        elif self.gone is None:
            self.gone = now
        elif now - self.gone >= 0.65:
            return self.locked
        return None
