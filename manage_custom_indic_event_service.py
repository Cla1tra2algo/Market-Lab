from pathlib import Path
from importlib.util import module_from_spec, spec_from_file_location
from database import *

def import_custom_indic(ressources: MarketLabRessources, custom_file, custom_indic, base_indic):

    CUSTOM_FILE = Path(__file__).resolve().parent / custom_file

    spec = spec_from_file_location(custom_file, CUSTOM_FILE)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)

    custom_indicator_dict = getattr(module, custom_indic, {})

    base_indic = ressources.add_multiple_indicators(custom_indicator_dict, base_indic)
    
    return base_indic


def import_custom_indic(ressources: MarketLabRessources, custom_file, custom_event, base_event):

    CUSTOM_FILE = Path(__file__).resolve().parent / custom_file

    spec = spec_from_file_location(custom_file, CUSTOM_FILE)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)

    custom_indicator_dict = getattr(module, custom_event, {})

    base_event = ressources.add_multiple_event(custom_indicator_dict, base_event)

    return base_event