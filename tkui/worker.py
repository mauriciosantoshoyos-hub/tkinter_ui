"""Background work with results delivered on the Tk thread.

    worker = Worker(root, on_busy=status.busy)
    worker.submit(lambda: slow_call(query), done)     # done(result, error) on Tk thread
    worker.post(callback, *args)                     # from a worker thread: run on Tk thread
    worker.close()                                   # on window close

Never touch Tk widgets or variables inside ``work``; capture inputs first.
Coroutine functions/awaitables are run with asyncio.run.
"""
import asyncio
import inspect
import queue
from concurrent.futures import ThreadPoolExecutor


class Worker:
    def __init__(self, root, threads=1, interval=20, batch=50, on_busy=None, name='tkui-worker'):
        self.root = root
        self.executor = ThreadPoolExecutor(max_workers=threads, thread_name_prefix=name)
        self.queue = queue.Queue()
        self.interval, self.batch = interval, batch
        self.on_busy = on_busy
        self.pending = 0
        self.closed = False
        self._poll_id = root.after(interval, self._poll)

    @property
    def busy(self):
        return self.pending > 0

    def submit(self, work, done=None):
        """Run ``work()`` off-thread; ``done(result, error)`` runs on the Tk thread."""
        if self.closed:
            raise RuntimeError('Worker is closed')
        self.pending += 1
        if self.pending == 1 and self.on_busy:
            self.on_busy(True)

        def run():
            try:
                result = work()
                if inspect.isawaitable(result):
                    result = asyncio.run(result)
                self.queue.put((self._finish, (done, result, None)))
            except Exception as exc:  # noqa: BLE001 - delivered to the Tk thread
                self.queue.put((self._finish, (done, None, exc)))
        self.executor.submit(run)

    def post(self, callback, *args):
        """Thread-safe: schedule ``callback(*args)`` on the Tk thread (progress, tokens)."""
        self.queue.put((callback, args))

    def _finish(self, done, result, error):
        self.pending -= 1
        try:
            if done:
                done(result, error)
            elif error is not None:
                raise error
        finally:
            if self.pending == 0 and self.on_busy:
                self.on_busy(False)

    def _poll(self):
        # Bounded per tick so a fast token stream cannot starve Tk events.
        for _ in range(self.batch):
            try:
                callback, args = self.queue.get_nowait()
            except queue.Empty:
                break
            callback(*args)
        if not self.closed:
            self._poll_id = self.root.after(self.interval, self._poll)

    def drain(self):
        """Deliver everything queued now (tests, shutdown)."""
        while True:
            try:
                callback, args = self.queue.get_nowait()
            except queue.Empty:
                return
            callback(*args)

    def close(self, wait=True):
        self.closed = True
        try:
            self.root.after_cancel(self._poll_id)
        except Exception:  # noqa: BLE001 - root may already be destroyed
            pass
        self.executor.shutdown(wait=wait)
