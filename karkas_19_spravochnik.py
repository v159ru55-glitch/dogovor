import json
import os
import sys
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import monotonic, sleep


APPLICATION_DIRECTORY = Path(sys.executable if getattr(sys, "frozen", False) else __file__).parent
HISTORY_PATH = APPLICATION_DIRECTORY / "history.json"
JOURNAL_PATH = APPLICATION_DIRECTORY / "journal.txt"


if os.name == "nt":
    import msvcrt

    def set_lock(file, locked):
        file.seek(0)
        mode = msvcrt.LK_NBLCK if locked else msvcrt.LK_UNLCK
        msvcrt.locking(file.fileno(), mode, 1)

else:
    import fcntl

    def set_lock(file, locked):
        mode = fcntl.LOCK_EX | fcntl.LOCK_NB if locked else fcntl.LOCK_UN
        fcntl.flock(file.fileno(), mode)


@contextmanager
def file_write_lock(path):
    lock_path = path.with_name(path.name + ".lock")
    with lock_path.open("a+b") as lock_file:
        deadline = monotonic() + 2
        while True:
            try:
                set_lock(lock_file, True)
                break
            except OSError as error:
                if monotonic() >= deadline:
                    raise OSError("Файл занят.") from error
                sleep(0.05)

        try:
            yield
        finally:
            set_lock(lock_file, False)


def read_history():
    try:
        with HISTORY_PATH.open(encoding="utf-8-sig") as file:
            entries = json.load(file)
    except FileNotFoundError:
        return []

    if not isinstance(entries, list) or not all(isinstance(item, str) for item in entries):
        raise ValueError("История должна содержать список строк.")
    return entries


def load_history():
    with file_write_lock(HISTORY_PATH):
        return read_history()


def save_history(entries):
    temporary_path = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=HISTORY_PATH.parent,
            prefix="history.", suffix=".tmp", delete=False,
        ) as file:
            temporary_path = Path(file.name)
            json.dump(entries, file, ensure_ascii=False, indent=2)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        temporary_path.replace(HISTORY_PATH)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
    return entries


def append_history(entry):
    with file_write_lock(HISTORY_PATH):
        entries = read_history()
        entries.append(entry)
        return save_history(entries)


def clear_history():
    with file_write_lock(HISTORY_PATH):
        return save_history([])


def append_journal(level, entry):
    line = " ".join(entry.splitlines())
    with file_write_lock(JOURNAL_PATH):
        with JOURNAL_PATH.open("a", encoding="utf-8") as file:
            file.write(f"[{level}] {line}\n")
