"""One owner thread for device access; consumers only read a snapshot."""
import threading
import time


class ControllerReader:
    def __init__(self, read, cleanup, interval=0.030, disconnected_interval=1.0):
        self._read = read
        self._cleanup = cleanup
        self._interval = interval
        self._disconnected_interval = disconnected_interval
        self._snapshot = (None, "xbox")
        self._last_poll = float("-inf")
        self._request = threading.Event()
        self._stop = threading.Event()
        self._start_lock = threading.Lock()
        self._thread = None
        self._index = 0

    def get(self, index=0):
        if self._stop.is_set():
            return (None, "xbox")
        with self._start_lock:
            self._index = index
            if self._thread is None:
                self._thread = threading.Thread(target=self._run, name="BakkyController", daemon=True)
                self._thread.start()
        self._request.set()
        return self._snapshot

    def _run(self):
        try:
            while not self._stop.is_set():
                self._request.wait()
                self._request.clear()
                if self._stop.is_set():
                    break
                interval = self._interval if self._snapshot[0] is not None else self._disconnected_interval
                if time.monotonic() - self._last_poll < interval:
                    continue
                try:
                    self._snapshot = self._read(self._index)
                except Exception:
                    self._snapshot = (None, "xbox")
                self._last_poll = time.monotonic()
        finally:
            self._cleanup()

    @property
    def controller_type(self):
        return self._snapshot[1]

    def stop(self):
        self._stop.set()
        self._request.set()
        if self._thread is not None and self._thread is not threading.current_thread():
            self._thread.join(timeout=0.5)
