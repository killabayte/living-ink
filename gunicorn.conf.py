"""Gunicorn reads this file when it starts in this folder, as ./start does."""

import signal


def post_worker_init(worker):
    # Ctrl+C reaches the worker twice: from the terminal and from the main process.
    # The second signal can catch the first one half done and block the worker for
    # 30 seconds. So only the main process listens to Ctrl+C and stops the worker.
    signal.signal(signal.SIGINT, signal.SIG_IGN)
