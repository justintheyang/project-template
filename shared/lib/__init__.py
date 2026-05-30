"""Project library — shared utilities across studies.

Submodules are NOT auto-imported here — importing `lib` is cheap. Pull what
you need by path:

    from lib.paths import PROJECT_ROOT, STUDIES, study, study_data, study_config
    from lib.theme import apply_theme, PALETTE
    from lib.jspsych import load_all, expand_response_json
    from lib.osf_data_handler import OSFHandler
    from lib.cluster import sync_up, sync_down

Lazy imports keep heavy deps (matplotlib via theme, osfclient via
osf_data_handler, fire via cluster) out of the way until a consumer
actually asks for them.
"""
