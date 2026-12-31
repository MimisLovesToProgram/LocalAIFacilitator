from localmodels.ollama_service import ensureOllamaServerActive, HOST, ollama_node_name, ollama_server_ip
import os, subprocess

def downloadModel(modelname:str):
  """
  Download a local AI model into the ollama service's models folder.
  """

  # 11434 is the service's default port
  try:
    ensureOllamaServerActive(ollama_server_ip, 11434)
  except RuntimeError:
    print("There is no ollama server running on port 11434, ollama's default. Ask an administrator to start the server with 'sudo systemctl start ollama', then try this again.")
    print("Alternatively, after the server is started, ask them to run 'ollama pull [MODELNAME]' to download the model without this command.")
    print("This is needed because regular users can't normally write to ollama's default directory to store models.")
    exit()

  env = {**os.environ, "OLLAMA_HOST": f"{HOST}:11434"}
  subprocess.run(["srun", "-w", ollama_node_name, "ollama", "pull", modelname], env=env, check=True)