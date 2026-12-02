# ------------------------------------------------------------
# Optional import of SISSO++ (sissopp)
# ------------------------------------------------------------
#
# sissopp is not available on PyPI, so it can not be installed together with
# the app. The app starts without it, but the SISSO models can not be trained.

import warnings

SISSOPP_MISSING_MESSAGE = (
    "SISSO++ (the `sissopp` Python package) is not installed, so SISSO models can not "
    "be trained. Install it from conda-forge (`conda install -c conda-forge sissopp`) "
    "or from source (https://gitlab.com/sissopp_developers/sissopp) "
    "and restart the app."
)

try:
    from sissopp.sklearn import SISSORegressor
    from sissopp.postprocess.load_models import load_model

    SISSOPP_AVAILABLE = True
except ImportError:
    SISSOPP_AVAILABLE = False
    warnings.warn(SISSOPP_MISSING_MESSAGE, stacklevel=2)

    def _sissopp_missing(*args, **kwargs):
        raise ImportError(SISSOPP_MISSING_MESSAGE)

    SISSORegressor = _sissopp_missing
    load_model = _sissopp_missing
