# To make a new ollama server temporarily, if one doesn't exist
from localmodels.ollama_service import openTemporaryOllamaServerIfNotExists, closeTemporaryOllamaServer, all_env, HOST, temp_ollama_server_port

# To stop the models
import subprocess

def stopModel(modelname:str, stopall=False) -> None:
    """
    Stop a model running locally with Ollama.
    """

    openTemporaryOllamaServerIfNotExists(makeNew=True)
    env = {**all_env, "OLLAMA_HOST": f"{HOST}:{temp_ollama_server_port}"}

    if not stopall:
        try:
            subprocess.run(["ollama", "stop", modelname], env=env, check=True) # TODO: Run this with slurm in the node dedicated to ollama (to be given by the user on slurm_defaults)
        except:
            pass
    else:
        # First get a list of all models currently running
        ollamaPsResult = subprocess.run("ollama ps | tail +2 | awk '{print $1}'", shell=True, capture_output=True, text=True) # TODO: Run this with slurm in the node dedicated to ollama (to be given by the user on slurm_defaults)
        models = ollamaPsResult.stdout.rstrip().split("\n")

        for model in models:
            try:
                result = subprocess.run(["ollama", "stop", model], env=env, capture_output=True, text=True) # TODO: Run this with slurm in the node dedicated to ollama (to be given by the user on slurm_defaults)
            except:
                print(f"Couldn't stop model {model}. Stdout: {result.stdout}\nStderr: {result.stderr}")

    closeTemporaryOllamaServer()