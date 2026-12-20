"""Stable per-repetition seeds, independent of process hash randomization."""
import hashlib


def derive_seed(seed, repetition, namespace):
    return int.from_bytes(hashlib.sha256(f"{seed}:{repetition}:{namespace}".encode()).digest()[:4], "big")
