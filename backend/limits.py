"""Process-local request limits for a single public app worker."""
import time
from collections import deque
from threading import Lock

from fastapi import HTTPException


class MinuteLimit:
    def __init__(self, maximum):
        self.maximum=maximum
        self.calls=deque()
        self.lock=Lock()

    def allow(self):
        with self.lock:
            now=time.monotonic()
            while self.calls and self.calls[0]<=now-60:
                self.calls.popleft()
            if len(self.calls)>=self.maximum:
                return False
            self.calls.append(now)
            return True


auth_limit=MinuteLimit(30)
model_limit=MinuteLimit(10)


def limit_auth():
    from .db import public_hosts
    if public_hosts() and not auth_limit.allow():
        raise HTTPException(429,"REQUEST_LIMIT",headers={"Retry-After":"60"})
