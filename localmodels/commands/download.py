from localmodels.ollama_service import ensureOllamaServerActive, HOST
import os, subprocess

def downloadModel(modelname:str):
  """
  Download a local AI model into the ollama service's models folder.
  """

  # 11434 is the service's default port
  try:
    ensureOllamaServerActive(11434) # TODO: Use the IP you'll get when opening the slurm job
  except RuntimeError:
    print("There is no ollama server running on port 11434, ollama's default. Ask an administrator to start the server with 'sudo systemctl start ollama', then try this again.")
    print("Alternatively, after the server is started, ask them to run 'ollama pull [MODELNAME]' to download the model without this command.")
    print("This is needed because regular users can't normally write to ollama's default directory to store models.")
    exit()

  env = {**os.environ, "OLLAMA_HOST": f"{HOST}:11434"}
  subprocess.run(["ollama", "pull", modelname], env=env, check=True) # TODO: Run this with slurm in the node dedicated to ollama (to be given by the user on slurm_defaults)