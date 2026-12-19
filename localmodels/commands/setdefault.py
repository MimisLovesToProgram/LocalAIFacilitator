import json

def getDefaultSlurmResources(defaults_filepath, required_keys):
    """
    Reads the file from defaults_filepath to get the current default resources set for slurm.
    Returns a dictionary with these values. Make sure the dictionary has all of the keys required in required_keys
    """
    d = {}
    with open(defaults_filepath) as defaults:
        d = json.load(defaults)

    for key in required_keys:
        if not key in d:
            raise KeyError(f"Didn't receive required key: {key}")

    return d