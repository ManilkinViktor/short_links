import logging
import logging.handlers
import queue
import sys

_listener: logging.handlers.QueueListener | None = None


def setup_logging(debug: bool = False) -> None:
    level = logging.DEBUG if debug else logging.INFO
    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )

    # Actual sink runs in a background thread — never touches the event loop.
    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(formatter)

    # logger.log() enqueues to SimpleQueue (non-blocking, no GIL contention).
    log_queue: queue.SimpleQueue[logging.LogRecord] = queue.SimpleQueue()
    queue_handler = logging.handlers.QueueHandler(log_queue)

    root = logging.getLogger()
    root.setLevel(level)
    root.handlers.clear()
    root.addHandler(queue_handler)

    global _listener
    _listener = logging.handlers.QueueListener(log_queue, stream_handler, respect_handler_level=True)
    _listener.start()

    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.error").setLevel(logging.INFO)
    if not debug:
        logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)


def shutdown_logging() -> None:
    if _listener is not None:
        _listener.stop()
