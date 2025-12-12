from .base import LearningMethod
from .spaced_repetition import SpacedRepetitionMethod
from .leitner import LeitnerMethod
from .fixed_interval import FixedIntervalMethod
from .waterfall import WaterfallMethod
from .mixed import MixedMethod

METHODS: dict[str, LearningMethod] = {
    "spaced_repetition": SpacedRepetitionMethod(),
    "leitner": LeitnerMethod(),
    "fixed_interval": FixedIntervalMethod(),
    "waterfall": WaterfallMethod(),
    "mixed": MixedMethod(),
}

DEFAULT_METHOD_KEY = "spaced_repetition"

def get_method(name: str) -> LearningMethod:
    return METHODS.get(name, METHODS[DEFAULT_METHOD_KEY])

def list_methods() -> list[tuple[str, str]]:
    return [
        ("spaced_repetition", "Intervalli takrorlash"),
        ("leitner", "Leitner kartochkalar usuli"),
        ("fixed_interval", "Har doim bir xil interval"),
        ("waterfall", "Waterfall (blok-blok)"),
        ("mixed", "Aralash usul"),
    ]
