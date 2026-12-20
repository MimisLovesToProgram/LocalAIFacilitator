# To find the chat file
from pathlib import Path

# To parse the chat file & ollama options
import json

# To run the slurm job for ollama serve
import subprocess

# To query ollama and ask it to use the server you run via slurm
from ollama import Client

# To make sure the ollama server is running before submitting requests
import time
import requests

# The name for the Slurm job operating ollama serve
OLLAMA_SERVER_SLURM_JOBNAME = "ollama_server"

def ensureOllamaServerActive() -> None:
  """
  Try pinging the ollama server. If it responds, exit the function and continue normally.
  Otherwise, throw an error that the server didn't start
  """

  for _ in range(30):
    try:
      requests.get("http://localhost:11434/api/tags", timeout=2)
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
  ollama_serve_status = subprocess.run("pgrep -a ollama | grep serve", shell=True, capture_output=True, text=True)

  if ollama_serve_status.stdout == "":
    # If it's not running, run it with Slurm.
    subprocess.Popen(
        slurm_params,
        env={"OLLAMA_MODELS": "/usr/share/ollama/.ollama/models"}, # The default path for models
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        text=True,
        start_new_session=True
    )

  else:
    # If it's running, check if it's on Slurm. It's job name should always be OLLAMA_SERVER_SLURM_JOBNAME
    ollama_serve_slurm = subprocess.run(f"squeue -h --name {OLLAMA_SERVER_SLURM_JOBNAME}", shell=True, capture_output=True, text=True)
    
    # If it's not on Slurm, stop the service & run it on Slurm, unless the user has no problem with this
    if ollama_serve_slurm.stdout == "" and not keep_ollama_server:
      print("""
IMPORTANT! Ollama's server is currently running outside of slurm (likely as a service in systemctl).
If it's queried that way, Slurm can have no effect, so expect no resource allocation.
To stop this service temporarily & run it using Slurm, 'systemctl stop ollama' needs to be ran. The service can be restarted anytime with 'systemctl restart ollama'.
Or, you can let the command run normally on the already running ollama server without slurm, by passing --keep-ollama-server
""")
      choice = input("Do you wish to continue with running the ollama server from Slurm? [y/n] ").lower()
      if choice == "y":
        stop_ollama = subprocess.run("systemctl stop ollama", shell=True, capture_output=True, text=True)

        # If the stop failed, either ask the user to stop running the ollama server themselves
        if stop_ollama.returncode != 0:
          print(
f"""
ERROR: Failed to stop the currently running ollama server. Message: {stop_ollama.stderr}
If you wish to continue normally, either:
a) execute the following command to manually stop the ollama server (then the command will start it with Slurm):

sudo systemctl stop ollama

b) Ignore this error, by passing --keep-ollama-server to the chat subcommand.

""")
          exit(4)

        else:
          # If stopping ollama succeeded, start it on slurm.
          print("Starting ollama server on Slurm...")
          subprocess.Popen(
            slurm_params,
            env={"OLLAMA_MODELS": "/usr/share/ollama/.ollama/models"}, # The default path for models
            stdin=subprocess.DEVNULL,
            # stdout=subprocess.DEVNULL,
            # stderr=subprocess.DEVNULL,
            text=True,
            start_new_session=True
          )


def mainMessageLoop(client:Client, chathistory:list, ollama_params:dict) -> None:
  """
  The main while loop where the user gives a query and the AI responds.
  Messages & inputs are printed / asked for normally, respectively.
  Since chathistory is a reference to the actual list on memory, appending will append to the list in the main function too.
  Therefore, the new chat is normally being recorded to be saved afterwards.
  """
  
  # Repeatedly get the user's queries and stop with /bye. TODO: ALSO ADD THE CONSUMPTION CALLS!
  query = input(">>> ")
  while query != "/bye":
    chathistory.append( {"role": "user", "content": query} )

    # Fill the past messages to ollama_params
    ollama_params["messages"] = chathistory

    # Send the query
    stream = client.chat(**ollama_params)
    response = ""

    for chunk in stream:
      response += chunk.message.content
      print(chunk.message.content, end="", flush=True)

    print() # Newline after generation

    # Save the response in the chathistory
    chathistory.append( {"role": "assistant", "content": response} )

    query = input("\n>>> ")


def interactiveChat(ollama_params:dict, slurm_params:list, chatid:int = -1, keep_ollama_server=False) -> None:
  """
  Chat with a model. Supports loading past conversations via a json file. Creates a Slurm process to run the AI (ollama serve).
  Receives a dictionary for the ollama chat / generate prompt, a list for all the parameters slurm needs (resources),
  and a chat ID (if it's -1 it's a new chat, otherwise we load a past chat if it exists)
  Returns nothing, but saves the conversation data in the chats.json file.
  """

  chats = {}
  chatsFilePath = str( Path(__file__).resolve().parent.parent / "chats.json" )
  with open(chatsFilePath) as chatfile:
    chats = json.load(chatfile)

  # Throw an error message & quit if the chat requested doesn't exist
  if not chatid in chats and chatid != -1:
    print(f"ERROR: The chat requested ({chatid}) does not exist! Run 'localmodels list chats' to see the list of available chats.")
    exit(1)

  ensureOllamaServerRunsOnSlurm(slurm_params, keep_ollama_server)
  ensureOllamaServerActive()

  client = Client(host="http://localhost:11434")

  if chatid != -1:
    # If the chat does exist, print the chat history and let the user continue.
    # Here, chathistory is a list of dictionaries with past roles and message contents, e.g. [{"role": "user", "content": "hi"}, ...]
    chathistory = chats[chatid]
    for message in chathistory:
      if message["role"] == "user":
        print(f">>> {message['content']}")

      elif message["role"] == "assistant":
        print(message["content"])

    # The chathistory is passed as a reference to the list so appends inside the function also change it here.
    mainMessageLoop(client, chathistory, ollama_params)

    # After finishing, write the new chat history to chats.json
    chats[chatid] = chathistory
    with open(chatsFilePath, "w") as chatfile:
      json.dump(chats, chatfile, indent=4)

  else:
    chathistory = []
    if len(chats) != 0:
      newChatId = int(list(chats.keys())[-1]) + 1 # Take the last chat id and increment it +1
    else:
      newChatId = 0 # If there are no chats, the first chat id is 0.

    # The chathistory is passed as a reference to the list so appends inside the function also change it here.
    mainMessageLoop(client, chathistory, ollama_params)

    # After finishing, write the new chat history to chats.json
    chats[newChatId] = chathistory
    with open(chatsFilePath, "w") as chatfile:
      json.dump(chats, chatfile, indent=4)