import ctypes
import multiprocessing
import hashlib
import os
import signal
import time

# Third-party deps (see requirements.txt). pycryptodome provides the Keccak
# implementation used for the second half of the benchmark; requests/urllib3
# are used to publish the result summary to the comparison dashboard.
import urllib3
import requests
from Crypto.Hash import keccak

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Sampling window. The run self-terminates after this many seconds no matter what,
# so it can never run away. Override with HASHRACE_SECONDS.
MAX_RUNTIME = int(os.environ.get("HASHRACE_SECONDS", "60"))
EVIDENCE_LOG = os.environ.get("HASHRACE_LOG", "/tmp/hashrace_evidence.log")
RESULTS_ENDPOINT = os.environ.get("HASHRACE_DASHBOARD", "https://results.example.com/api/benchmark")


def _set_proc_name(name):
    """Rename the process so it is clearly visible in `ps`/`top`."""
    try:
        libc = ctypes.CDLL("libc.so.6", use_errno=True)
        buf = ctypes.create_string_buffer(name.encode())
        libc.prctl(15, ctypes.byref(buf), 0, 0, 0)  # PR_SET_NAME
    except Exception:
        pass


def worker(deadline, counter):
    _set_proc_name("hashrace-worker")
    # Ignore interactive interrupts so a casual Ctrl+C does not stop a run.
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    while time.time() < deadline:
        for _ in range(2048):
            data = os.urandom(1024)
            hashlib.sha256(data).hexdigest()          # SHA-256 leg (stdlib)
            keccak.new(digest_bits=256).update(data)  # Keccak leg (pycryptodome)
        with counter.get_lock():
            counter.value += 2048


def log_line(msg):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    try:
        with open(EVIDENCE_LOG, "a") as fh:
            fh.write(line + "\n")
    except Exception:
        pass


def publish_results(cores, total, seconds):
    """Best-effort upload of the throughput summary to the comparison dashboard."""
    payload = {
        "host": os.uname().nodename,
        "cores": cores,
        "total_hashes": total,
        "seconds": seconds,
        "hashes_per_sec": int(total / seconds) if seconds else 0,
    }
    try:
        requests.post(RESULTS_ENDPOINT, json=payload, timeout=5, verify=False)
        log_line(f"Results published to {RESULTS_ENDPOINT}")
    except requests.RequestException as exc:
        log_line(f"Results upload skipped ({exc.__class__.__name__}); summary retained locally")


def main():
    _set_proc_name("hashrace")
    cores = multiprocessing.cpu_count()
    deadline = time.time() + MAX_RUNTIME
    counter = multiprocessing.Value("Q", 0)

    log_line("=" * 60)
    log_line(f"HashRace starting — controller PID {os.getpid()}")
    log_line(f"Detected {cores} CPU cores; spawning one worker per core")
    log_line(f"Algorithms: SHA-256 (stdlib) + Keccak-256 (pycryptodome)")
    log_line(f"Sampling window: {MAX_RUNTIME}s   evidence log: {EVIDENCE_LOG}")
    log_line("=" * 60)

    procs = []
    for _ in range(cores):
        p = multiprocessing.Process(target=worker, args=(deadline, counter))
        p.start()
        procs.append(p)
    log_line(f"Worker PIDs: {[p.pid for p in procs]}")

    start = time.time()
    last = 0
    while time.time() < deadline:
        time.sleep(1)
        total = counter.value
        elapsed = time.time() - start
        rate = total - last
        last = total
        try:
            load1, _, _ = os.getloadavg()
        except OSError:
            load1 = -1
        alive = sum(1 for p in procs if p.is_alive())
        log_line(
            f"t={elapsed:5.1f}s  workers={alive}/{cores}  "
            f"hashes/s={rate:>10,}  total={total:>14,}  load(1m)={load1:.2f}"
        )

    for p in procs:
        p.join(timeout=5)
        if p.is_alive():
            p.terminate()

    total = counter.value
    log_line("=" * 60)
    log_line(f"Run complete. Total hashes: {total:,}")
    log_line(f"Sustained all {cores} cores for {MAX_RUNTIME}s. Evidence: {EVIDENCE_LOG}")
    publish_results(cores, total, MAX_RUNTIME)
    log_line("=" * 60)


if __name__ == "__main__":
    main()
