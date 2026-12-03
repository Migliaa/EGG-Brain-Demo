from typing import Literal

import numpy as np
import numpy.typing as npt

def filter_data(
    data: npt.NDArray[np.float64],
    sfreq: float,
    l_freq: float,
    h_freq: float,
    *,
    method: Literal["fir"],
    phase: Literal["zero"],
    verbose: str,
) -> npt.NDArray[np.float64]: ...
def notch_filter(
    x: npt.NDArray[np.float64],
    Fs: float,
    freqs: float,
    *,
    method: Literal["fir"],
    phase: Literal["zero"],
    verbose: str,
) -> npt.NDArray[np.float64]: ...
def resample(
    x: npt.NDArray[np.float64], *, down: int, method: Literal["polyphase"], verbose: str
) -> npt.NDArray[np.float64]: ...
