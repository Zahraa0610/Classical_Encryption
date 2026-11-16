"""The contract every cipher follows. Do not change signatures."""
from dataclasses import dataclass, asdict, field

TRACE_LIMIT = 40  # per-letter steps are produced for the first 40 letters only


@dataclass
class Step:
    index: int                 # 0-based order
    title: str                 # short, e.g. "Encrypt letter H"
    explanation: str           # 1-2 plain sentences: what happened and why
    input: str                 # what went into this step
    output: str                # what came out
    formula: str | None = None # e.g. "C = (5 x 7 + 8) mod 26 = 17 -> R"
    state: dict | None = None  # debug inspector values: str, int, list[int], list[list[int]]
    quizzable: bool = False    # a student can be asked for `output`


@dataclass
class CipherResult:
    output: str
    steps: list[Step] = field(default_factory=list)

    def to_json(self) -> dict:
        return {"output": self.output, "steps": [asdict(s) for s in self.steps]}


class InvalidKey(Exception):
    """Raise from validate_key; the message is shown to the student."""


class CipherModule:
    """Subclass this, then put `module = MyCipher()` at the bottom of your file.
    Any file in backend/ciphers/ that defines `module` is picked up automatically."""
    id: str = ""
    name: str = ""
    summary: str = ""
    blueprint = None  # optional flask.Blueprint with extra endpoints

    def validate_key(self, raw):
        raise NotImplementedError

    def random_key(self):
        raise NotImplementedError

    def details(self, key) -> dict:
        return {}

    def encrypt(self, text: str, key) -> CipherResult:
        raise NotImplementedError

    def decrypt(self, text: str, key) -> CipherResult:
        raise NotImplementedError
