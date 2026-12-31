"""Typed lines, read in the background so that stop works at any moment."""
import queue
import threading

from sirius.commands import STOP, parse

END = None


class Lines:
    def __init__(self, source, on_stop, show=print):
        self.on_stop, self.show = on_stop, show
        self._waiting, self._closed = queue.Queue(), False
        threading.Thread(target=self._read, args=(source,), daemon=True).start()

    def _read(self, source):
        for line in source:
            if parse(line)[0] == STOP:
                self._drop_waiting()
                self.on_stop()
                self._waiting.put("stop")  # ends any open question
            else:
                self._waiting.put(line.strip())
        self._waiting.put(END)

    def _drop_waiting(self):
        while True:
            try:
                if self._waiting.get_nowait() is END:
                    self._closed = True
            except queue.Empty:
                return

    def _get(self, timeout=None):
        if self._closed:
            return END
        line = self._waiting.get(timeout=timeout)
        self._closed = line is END
        return line

    def next(self):
        """The next request, or None at the end of input."""
        while True:
            line = self._get()
            if line is END or line not in ("", "stop"):
                return line

    def confirm(self, question, timeout=60):
        """True only for a yes typed after the question."""
        self._drop_waiting()
        self.show(f"{question}. Type yes to allow it: ")
        try:
            answer = self._get(timeout)
        except queue.Empty:
            self.show("No answer, so no.")
            return False
        return answer is not END and answer.lower() in ("y", "yes")
