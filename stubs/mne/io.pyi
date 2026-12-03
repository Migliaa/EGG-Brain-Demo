from collections.abc import Sequence
from pathlib import Path
from typing import TypedDict

import numpy as np
import numpy.typing as npt

class Info(TypedDict):
    sfreq: float

class RawEDF:
    info: Info
    ch_names: list[str]
    def get_data(self, picks: Sequence[int]) -> npt.NDArray[np.float64]: ...

def read_raw_edf(input_fname: Path, *, preload: bool, verbose: str) -> RawEDF: ...
