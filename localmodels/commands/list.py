# To make a new ollama server temporarily, if one doesn't exist
from ollama_service import openTemporaryOllamaServerIfNotExists, closeTemporaryOllamaServer

# To get the downloaded models
import subprocess

def getDownloadedModels():
    """
    Check Ollama's locally downloaded models & return a list with their names.
    In case there is no ollama server running, try to make a temporary one just to get your results.
    """
    openTemporaryOllamaServerIfNotExists()

    ollamaListResult = subprocess.run("ollama list | tail +2 | awk '{print $1}'", shell=True, capture_output=True, text=True)
    models = ollamaListResult.stdout.rstrip().split("\n")

    # Before we quit, make sure the temporary ollama server is closed
    closeTemporaryOllamaServer()

    return models