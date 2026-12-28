"""CLI resource measurements around the reusable document service."""
import os
from threading import Event, Thread
from time import perf_counter

from .translate import InitializationError, translate_document


def measure(text, provider, progress, *, languages=("eng", "swh")):
    import psutil
    start = perf_counter()
    process = psutil.Process()
    initial = psutil.virtual_memory().available
    stats = dict(available_before=initial, min_available=initial, peak_rss=process.memory_info().rss)
    stop = Event()

    def sample():
        while not stop.wait(.1):
            stats["peak_rss"] = max(stats["peak_rss"], process.memory_info().rss)
            stats["min_available"] = min(stats["min_available"], psutil.virtual_memory().available)

    monitor = Thread(target=sample)
    monitor.start()
    try:
        try:
            import torch
            if torch.get_num_interop_threads() != 1:
                torch.set_num_interop_threads(1)
        except (ImportError, RuntimeError, OSError) as exc:
            raise InitializationError("CPU runtime unavailable") from exc
        if getattr(provider, "model", None) is None and psutil.virtual_memory().available < 3 * 2**30:
            raise InitializationError("Low memory")
        result = translate_document(text, provider, progress=progress, languages=languages)
    finally:
        stop.set()
        monitor.join()
    result[2].update(stats, runtime_s=perf_counter()-start, device="cpu", dtype="float32",
                     batch_size=1, threads=torch.get_num_threads(), interop=torch.get_num_interop_threads(),
                     cpu=os.getenv("PROCESSOR_IDENTIFIER"), physical_cores=psutil.cpu_count(False),
                     logical_cores=psutil.cpu_count(), ram=psutil.virtual_memory().total)
    return result
