# To make a new ollama server temporarily, if one doesn't exist
from localmodels.ollama_service import openTemporaryOllamaServerIfNotExists, closeTemporaryOllamaServer, all_env, HOST, temp_ollama_server_port, ollama_node_name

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
            subprocess.run(["srun", "-w", ollama_node_name, "ollama", "stop", modelname], env=env, check=True)
        except:
            pass
    else:
        # First get a list of all models currently running
        ollamaPsResult = subprocess.run("srun", "-w", ollama_node_name, "ollama ps | tail +2 | awk '{print $1}'", shell=True, capture_output=True, text=True)
        models = ollamaPsResult.stdout.rstrip().split("\n")

        for model in models:
            try:
                result = subprocess.run(["srun", "-w", ollama_node_name, "ollama", "stop", model], env=env, capture_output=True, text=True)
            except:
                print(f"Couldn't stop model {model}. Stdout: {result.stdout}\nStderr: {result.stderr}")

    closeTemporaryOllamaServer()