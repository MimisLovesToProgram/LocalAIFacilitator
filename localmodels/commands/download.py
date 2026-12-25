from ollama_service import ensureOllamaServerActive, OLLAMA_HOST
import os, subprocess

def downloadModel(modelname:str):
  """
  Download a local AI model into the ollama service's models folder.
  """

  # 11434 is the service's default port
  try:
    ensureOllamaServerActive(11434)
  except RuntimeError:
    print("There is no ollama server running on port 11434, ollama's default. Ask an administrator to start the server with 'sudo systemctl start ollama', then try this again.")
    print("This is needed because regular users can't normally write to ollama's default directory to store models.")
    exit()

  env = {**os.environ, "OLLAMA_HOST": f"{OLLAMA_HOST}:11434"}
  subprocess.run(["ollama", "pull", modelname], env=env, check=True)