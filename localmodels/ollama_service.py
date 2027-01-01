# To make sure the ollama server is running before submitting requests
import time
import requests

# To run necessary commands for the ollama server
import subprocess

# To get the rest of the environment variables we have here, to then add the extra we need for OLLAMA_MODELS:
import os

# To check of ports to run a temporary ollama server
import socket

# To get the default ollama node name
from localmodels.commands.setdefault import getDefaultSlurmResources


# The name for the Slurm job operating ollama serve
OLLAMA_SERVER_SLURM_JOBNAME = "ollama_server"

# Where the ollama server will answer
HOST = "0.0.0.0"

# The IP of the compute node running the ollama server, so it can be accessed by requests from the login node, and the node's name.
ollama_server_data = getDefaultSlurmResources(["ollama-node", "ollama-node-ip"])
ollama_server_ip = ollama_server_data["ollama-node-ip"]
ollama_node_name = ollama_server_data["ollama-node"]

# When the ollama server is started with Slurm, get it's job id to give to the consumption functions.
ollama_server_slurm_jobid = None

# The variable holding the process object created by openTemporaryOllamaServerIfNotExists, so closeTemporaryOllamaServer can stop it. Also setting that server's port
temp_ollama_server_process = None
temp_ollama_server_port = 11434

# When opening a parallel ollama server to avoid closing a currently running one, we need to keep track of which port that one uses.
ollama_server_port = 11434

# Getting environment variables & adding the default path for models
all_env = dict(os.environ)
all_env.update({"OLLAMA_MODELS": "/usr/share/ollama/.ollama/models", "OLLAMA_HOST": f"{HOST}:{ollama_server_port}"})

# WARNING!!! Each function using this and closeTemporaryOllamaServer currently call both, so if many functions do that, you'll be opening & closing ollama servers all the time.
# This is a performance issue to think about if it becomes concerning. For the time being focus on the command working.

# Tip for later: If you see the most time taken in the functions using temporary servers is actually setting up the server, consider making a function for the chat subcommand to both get the defaults and the downloaded models with one temp server
def openTemporaryOllamaServerIfNotExists(makeNew=False) -> None:
  """
  If there is no ollama server already running, some functions such as determining the default model or seeing downloaded models require using ollama.
  Therefore, in these cases, we can quickly create an ollama server here to get this info,
  then if it's needed by the user's command, the server can normally start on Slurm later.
  If the user specifically wants to create a new ollama server (to avoid closing an existing one, but make that server point to different OLLAMA_MODELS, those for the ollama user), we have the makeNew parameter.
  """

  global temp_ollama_server_process, temp_ollama_server_port

  status = subprocess.run("pgrep -a ollama | grep serve", shell=True, capture_output=True, text=True)
  if status.stdout != "" and not makeNew:
    return

  # First free port from 11434 upwards
  for port in range(11434, 11534):
    with socket.socket() as s:
      if s.connect_ex((ollama_server_ip, port)) != 0:
        break
  else:
    raise RuntimeError("No free port for ollama")

  hostWithPort = f"{HOST}:{port}"
  temp_ollama_server_process = subprocess.Popen(
    ["srun", "-w", ollama_node_name, "ollama", "serve"],
    env={**all_env, "OLLAMA_HOST": hostWithPort, "OLLAMA_NOPRUNE": "1"},
    stdin=subprocess.DEVNULL,
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
  )
  temp_ollama_server_port = port

  # Wait for it to respond
  try:
    ensureOllamaServerActive(ollama_server_ip, port)
  except:
    closeTemporaryOllamaServer()
    raise


def closeTemporaryOllamaServer() -> None:
  """
  Used to stop the temporary ollama server created by openTemporaryOllamaServerIfNotExists.
  """

  global temp_ollama_server_process, temp_ollama_server_port

  if temp_ollama_server_process is not None:
    temp_ollama_server_process.terminate()
    temp_ollama_server_process.wait(timeout=5)
    temp_ollama_server_process = None
    temp_ollama_server_port = 11434


def ensureOllamaServerActive(serverIp, port=None) -> None:
  """
  Try pinging the ollama server. If it responds, exit the function and continue normally.
  Otherwise, throw an error that the server didn't start
  """

  port = port or ollama_server_port

  for _ in range(30):
    try:
      requests.get(f"http://{serverIp}:{port}/api/tags", timeout=2)
      break
    except requests.RequestException:
      time.sleep(1)
  else:
    raise RuntimeError("Ollama server failed to start!")


def ensureOllamaServerRunsOnSlurm(slurm_params:list, keep_ollama_server:bool) -> None:
  """
  Check if the ollama server is running. If it's not, immediately start it on Slurm.
  If it is:
  1) If it's not running on Slurm, kill it & restart it on Slurm
  2) If it's running on Slurm, do nothing
  """

  # See if the ollama server is running. Below, making sure it always runs on slurm.
  ollama_serve_status = subprocess.run(f"srun -w {ollama_node_name} pgrep -a ollama | grep serve", shell=True, capture_output=True, text=True)

  if ollama_serve_status.stdout == "":
    # If it's not running, run it with Slurm.
    startSlurmProcessAndGetIP(slurm_params)

  else:
    # If it's running, check if it's on Slurm. It's job name should always be OLLAMA_SERVER_SLURM_JOBNAME
    ollama_serve_slurm = subprocess.run(f"squeue -h --name {OLLAMA_SERVER_SLURM_JOBNAME}", shell=True, capture_output=True, text=True)
    
    # If it's not on Slurm, stop the service & run it on Slurm, unless the user has no problem with this
    if ollama_serve_slurm.stdout == "" and not keep_ollama_server:
      print("""
IMPORTANT! Ollama's server is currently running outside of slurm (likely as a service in systemctl).
If it's queried that way, Slurm can have no effect, so expect no resource allocation (and less accurate consumption metrics, if Slurm restricts devices with ConstrainDevices=yes).
To stop this service temporarily & run it using Slurm, 'systemctl stop ollama' needs to be ran. The service can be restarted anytime with 'systemctl restart ollama'.
Or, you can let the command run normally on the already running ollama server without slurm, by passing --keep-ollama-server.
Alternatively, a new ollama server can be started with Slurm, keeping the current one intact (and also not freeing the resources it uses. Although if that server is idle, it consumes little resources).
""")
      choice = input("\n[a] restart the current ollama server from Slurm?\n[b] Start a parallel ollama server on Slurm?\n[c] Keep the current one?\nChoice: ").lower()
      if choice == "a":
        stop_ollama = subprocess.run(f"srun -w {ollama_node_name} systemctl stop ollama", shell=True, capture_output=True, text=True)

        # If the stop failed, either ask the user to stop running the ollama server themselves
        if stop_ollama.returncode != 0:
          print(
f"""
ERROR: Failed to stop the currently running ollama server. Message: {stop_ollama.stderr}
If you wish to continue normally, either:
a) execute the following command to manually stop the ollama server (then the command will start it with Slurm):

sudo systemctl stop ollama

b) Re-run this command and choose to run an extra ollama server in parallel to the already running one.

c) Ignore this error, by passing --keep-ollama-server (for the 'chat' subcommand only).

""")
          exit(4)

        else:
          # If stopping ollama succeeded, start it on slurm.
          print("Starting ollama server on Slurm...")
          startSlurmProcessAndGetIP(slurm_params)

      elif choice == "b":
        # If they chose to open a parallel one, start it on slurm.
        print("Starting a parallel ollama server on Slurm...")

        # First free port from 11434 upwards
        for port in range(11434, 11534):
          with socket.socket() as s:
            if s.connect_ex((ollama_server_ip, port)) != 0:
              break
        else:
          raise RuntimeError("No free port for ollama")

        all_env.update({"OLLAMA_HOST": f"{HOST}:{port}"})
        startSlurmProcessAndGetIP(slurm_params)


def startSlurmProcessAndGetIP(slurm_params:list):
  """
  Get the regular slurm parameter list, and start a job.
  Also, get the node's name, IP (logic currently contained in slurm_params as we get them),
  and the slurm job's id.
  """

  job = subprocess.Popen(
    slurm_params,
    env=all_env,
    stdin=subprocess.DEVNULL,
    stdout=subprocess.PIPE,
    stderr=subprocess.DEVNULL,
    text=True
  )

  node_ip = job.stdout.readline().strip()  # blocks until the job starts
  node_name = job.stdout.readline().strip()
  job_id = job.stdout.readline().strip()
  if not node_ip or not node_name or not job_id:
    raise RuntimeError("srun ended without reporting an IP, nodename or job id")

  global ollama_server_ip
  ollama_server_ip = node_ip

  global ollama_node_name
  ollama_node_name = node_name

  global ollama_server_slurm_jobid
  ollama_server_slurm_jobid = job_id

  print(f"Server node: {node_ip} (nodename: {node_name})")
  print(f"(You can set this as the default node to run ollama commands with 'localmodels setdefault --ollama-node {node_name}')\n")
