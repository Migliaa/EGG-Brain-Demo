from typing import Literal

import numpy as np
import numpy.typing as npt

def psd_array_welch(
    x: npt.NDArray[np.float64],
    sfreq: float,
    *,
    n_fft: int,
    n_per_seg: int,
    n_overlap: int,
    window: Literal["hamming"],
    average: Literal["mean"],
    verbose: str,
) -> tuple[npt.NDArray[np.float64], npt.NDArray[np.float64]]: ...
