# -----------------------------------------------
# Plugin Discovery Utilities
# -----------------------------------------------

import importlib.util
import importlib
import os

def find_submodules(namespace: str):
    """
    Discover all submodules under a given namespace package.

    Parameters:
        namespace (str): Name of the namespace package (e.g., 'myapp.plugins')

    Returns:
        list of str: Sorted list of submodule names (directory names that do not start with "_")
    """
    try:
        ns_spec = importlib.util.find_spec(namespace)
        if ns_spec is None or ns_spec.submodule_search_locations is None:
            raise ImportError(f"Cannot find namespace {namespace}")
    except ImportError as e:
        print(e)
        return []

    submodules = set()
    for location in ns_spec.submodule_search_locations:
        if not os.path.isdir(location):
            continue
        for name in os.listdir(location):
            full_path = os.path.join(location, name)
            if os.path.isdir(full_path) and not name.startswith("_"):
                submodules.add(name)

    return sorted(submodules)

# Discover all valid plugin subpackages under this namespace
list_subpackages = find_submodules("sisso_active_learning_workflow_modules")

def get_subpackage_information(subpackage_name):
    """
    Dynamically import the 'information' module from a subpackage and extract its `information` variable.

    Parameters:
        subpackage_name (str): Name of the plugin submodule

    Returns:
        object: The `information` object defined in the submodule's 'information.py'
    """
    package = "sisso_active_learning_workflow_modules." + subpackage_name
    try:
        module = importlib.import_module(package + ".information")
    except ModuleNotFoundError as e:
        if e.name != package + ".information":
            raise
        # the module was called 'informations' in the plugins written for the earlier versions
        try:
            module = importlib.import_module(package + ".informations")
        except ModuleNotFoundError as legacy_error:
            if legacy_error.name != package + ".informations":
                raise
            raise e from None
    return module.information
