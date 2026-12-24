"""A small cache: Redis if REDIS_URL is set and answers, otherwise this program's own memory."""
import json
import logging
import threading
import time
from typing import Any, Optional

import redis

from src.utils.helpers import env_value

logger = logging.getLogger(__name__)
MAX_ENTRIES = 1000


class Cache:
    def __init__(self, url: str = ""):
        self._memory = {}
        self._lock = threading.Lock()
        self._redis = None
        if url:
            client = redis.Redis.from_url(url, decode_responses=True, socket_timeout=2, socket_connect_timeout=2)
            try:
                client.ping()
                self._redis = client
            except redis.RedisError as error:
                logger.warning("Redis does not answer (%s). Using memory.", type(error).__name__)

    @property
    def kind(self) -> str:
        return "Redis" if self._redis else "Memory"

    def get(self, key: str) -> Optional[Any]:
        if self._redis:
            try:
                value = self._redis.get(key)
                return None if value is None else json.loads(value)
            except redis.RedisError:
                return None
        with self._lock:
            value, expires = self._memory.get(key, (None, 0))
            return json.loads(value) if value is not None and expires > time.time() else None

    def set(self, key: str, value: Any, seconds: int) -> None:
        text = json.dumps(value)
        if self._redis:
            try:
                self._redis.setex(key, seconds, text)
            except redis.RedisError:
                pass
            return
        with self._lock:
            self._make_room()
            self._memory[key] = (text, time.time() + seconds)

    def count(self, key: str, seconds: int) -> int:
        """Adds one to a counter that starts again after this many seconds, and returns it."""
        if self._redis:
            try:
                total = self._redis.incr(key)
                if total == 1:
                    self._redis.expire(key, seconds)
                return total
            except redis.RedisError:
                pass        # count in memory instead, so that a limit still works
        with self._lock:
            self._make_room()
            value, expires = self._memory.get(key, ("0", 0))
            if expires <= time.time():
                value, expires = "0", time.time() + seconds
            total = json.loads(value) + 1
            self._memory[key] = (json.dumps(total), expires)
            return total

    def _make_room(self) -> None:
        if len(self._memory) >= MAX_ENTRIES:
            now = time.time()
            self._memory = {key: entry for key, entry in self._memory.items() if entry[1] > now}
            while len(self._memory) >= MAX_ENTRIES:
                self._memory.pop(next(iter(self._memory)))


cache = Cache(env_value("REDIS_URL"))
