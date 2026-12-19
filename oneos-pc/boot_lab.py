"""Isolated boot policy model. No EFI, bootloader, device or file access."""
from dataclasses import dataclass, replace
import hashlib
import json

OS = ("windows", "oneos")
LIMIT = 2


@dataclass(frozen=True)
class State:
    default: str
    once: str = ""
    pending: str = ""
    attempt: int = 0
    failures: int = 0
    recovery: bool = False

    def valid(self):
        return (self.default in OS and self.once in (*OS, "") and
                self.pending in (*OS, "") and not (self.once and self.pending) and
                type(self.attempt) is int and 0 <= self.attempt < 2**63 and
                type(self.failures) is int and 0 <= self.failures <= LIMIT and
                type(self.recovery) is bool and self.failures <= self.attempt and
                (not self.pending or self.attempt > self.failures) and
                (self.failures < LIMIT or self.recovery) and
                (not self.recovery or not (self.pending or self.once)))

    def request(self, current):
        if (not self.valid() or self.recovery or self.pending or self.once
                or current not in OS):
            raise ValueError("unsafe request")
        return replace(self, once=OS[1 - OS.index(current)])

    def acknowledge(self, target, attempt):
        if (not self.valid() or not self.pending or self.pending != target or
                type(attempt) is not int or self.attempt != attempt):
            raise ValueError("stale boot acknowledgement")
        return replace(self, pending="", failures=0)

    def encode(self):
        if not self.valid():
            raise ValueError("invalid journal")
        data = json.dumps(vars(self), sort_keys=True).encode()
        return hashlib.sha256(data).digest() + data


def read(record):
    if not isinstance(record, bytes) or not 32 < len(record) <= 512:
        raise ValueError("journal size")
    data = record[32:]
    if hashlib.sha256(data).digest() != record[:32]:
        raise ValueError("torn journal")
    state = State(**json.loads(data))
    if state.encode() != record:
        raise ValueError("noncanonical journal")
    return state


def select(record, verified, commit):
    """Return only a simulated decision after persisting consumption and attempt ID."""
    try:
        s = read(record)
        if s.recovery:
            return "recovery"
        failures = s.failures + bool(s.pending)
        target = s.once or s.default
        if (failures >= LIMIT or type(verified) not in (tuple, set, frozenset)
                or target not in verified or s.attempt == 2**63-1):
            new = replace(s, once="", pending="", failures=failures, recovery=True)
            target = "recovery"
        else:
            new = replace(s, once="", pending=target, attempt=s.attempt+1, failures=failures)
        if commit(new.encode()) is not True:
            return "recovery"
        return target
    except (TypeError, ValueError, OSError, RecursionError):
        return "recovery"
