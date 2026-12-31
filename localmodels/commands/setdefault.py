# To load & write into the slurm default resource json file
import json

# To access the filepath of slurm_defaults.json to provide to command functions
from pathlib import Path

def getDefaultSlurmResources(required_keys:list) -> dict:
    """
    Reads the file from default_resources_filepath to get the current default resources set for slurm.
    (given that the slurm_defaults.json file is located in the previous folder from this file)
    Returns a dictionary with the values required. Make sure the dictionary has all of the keys required in required_keys
    """

    d = {}
    default_resources_filepath = str( Path(__file__).resolve().parent.parent / "slurm_defaults.json" )
    with open(default_resources_filepath) as defaults:
        d = json.load(defaults)

    result = {}
    for key in required_keys:
        if not key in d:
            raise KeyError(f"Didn't receive required key from the defaults file: {key}")

        result[key] = d[key]

    return result


def setDefaultSlurmResources(defaultsChanged:dict) -> None:
    """
    Opens the file from default_resources_filepath to get the current default resources set for slurm.
    (given that the slurm_defaults.json file is located in the previous folder from this file)
    Gets it as a dictionary, changes the values we're given in defaultsChanged and writes it back.

    defaultsChanged is a dictionary with keys being the keys found in the JSON file, and the values being their new values. Only contains ones that have changed.
    """
    # Get the old defaults from the JSON file
    result = {}
    default_resources_filepath = str( Path(__file__).resolve().parent.parent / "slurm_defaults.json" )
    with open(default_resources_filepath) as defaults:
        result = json.load(defaults)

    # Change what has changed
    for key in defaultsChanged:
        result[key] = defaultsChanged[key]

    # Write it back to the file
    with open(default_resources_filepath, "w") as defaults:
        json.dump(result, defaults, indent=4)