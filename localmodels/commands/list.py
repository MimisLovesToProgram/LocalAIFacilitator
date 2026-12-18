import subprocess

def getDownloadedModels():
    """
    Check Ollama's locally downloaded models & return a list with their names.
    """
    ollamaListResult = subprocess.run("ollama list | tail +2 | awk '{print $1}'", shell=True, capture_output=True, text=True)
    models = ollamaListResult.stdout.rstrip().split("\n")
    return models