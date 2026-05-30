"""Models

Models defined here are *generative*: given parameters (and a seed),
they produce predictions/simulations. Their outputs land in
studies/<slug>/fits/ as .parquet artifacts and feed into analyses as
inputs.

Statistical models (brms, lme4) are NOT cognitive models in this sense;
those live in analysis code (analyses/<study>/<study>.qmd) and cache in
analyses/<study>/_cache/ (gitignored).

Example (replace with your project's models):

    from .rl_agent import RLAgent      
    from .bayesian_observer import BayesianObserver  

    __all__ = ["RLAgent", "BayesianObserver"]
"""

__all__: list[str] = []
