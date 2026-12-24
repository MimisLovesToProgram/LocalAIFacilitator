# To find the chat file
from pathlib import Path

# To parse the chat file & ollama options
import json

# To save a prompt's output file
import os, sys

# To query ollama, via another process (so the current one closes and the command line returns to normal while the AI works)
import subprocess

# To query ollama and ask it to use the server you run via slurm
from ollama import Client

# To get crucial functions for ensuring the ollama server properly runs
from ollama_service import ensureOllamaServerRunsOnSlurm, ensureOllamaServerActive, OLLAMA_HOST, ollama_server_port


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


# For now, built just for ollama models
def interactiveChat(ollama_params:dict, slurm_params:list, chatid:int = -1, keep_ollama_server=False) -> None:
  """
  Chat with a model. Supports loading past conversations via a json file. Creates a Slurm process to run the AI (ollama serve).
  Receives a dictionary for the ollama chat, a list for all the parameters slurm needs (resources),
  and a chat ID (if it's -1 it's a new chat, otherwise we load a past chat if it exists)
  Returns nothing, but saves the conversation data in the chats.json file.
  """

  json_chats = {}
  chatsFilePath = str( Path(__file__).resolve().parent.parent / "chats.json" )
  with open(chatsFilePath) as chatfile:
    json_chats = json.load(chatfile)

  # Because JSON only has string keys but you treat them as integers, convert them to ints here, and json will turn then back to strings when writing to the file.
  chats = {}
  for key, value in json_chats.items():
    chats[int(key)] = value

  # Throw an error message & quit if the chat requested doesn't exist
  if not chatid in chats and chatid != -1:
    print(f"ERROR: The chat requested ({chatid}) does not exist! Run 'localmodels list chats' to see the list of available chats.")
    exit(1)

  ensureOllamaServerRunsOnSlurm(slurm_params, keep_ollama_server)
  ensureOllamaServerActive()

  client = Client(host=f"http://{OLLAMA_HOST}:{ollama_server_port}")

  if chatid != -1:
    # If the chat does exist, print the chat history and let the user continue.
    # Here, chathistory is a list of dictionaries with past roles and message contents, e.g. [{"role": "user", "content": "hi"}, ...]
    chathistory = chats[chatid]
    for message in chathistory:
      if message["role"] == "user":
        print(f">>> {message['content']}")

      elif message["role"] == "assistant":
        print(message["content"] + "\n")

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


# Runs in its own process, after your command has exited
RESPONSE_WRITER = """
import json, subprocess, sys

url, payload, outfile = sys.argv[1:]
result = subprocess.run(
    ["curl", "-sS", "--fail-with-body", url, "-d", payload],
    capture_output=True, text=True,
)

with open(outfile, "w") as f:
    if result.returncode == 0:
        f.write(json.loads(result.stdout)["response"] + "\\n")
    else:
        f.write(f"Request failed: {result.stderr}{result.stdout}\\n")
"""

def promptGeneration(ollama_params:dict, slurm_params:list, keep_ollama_server=False) -> None:
  """
  Chat with a model, via a single prompt and response. Creates a Slurm process to run the AI (ollama serve).
  Requires to receive a dictionary for the ollama generative prompt, and a list for all the parameters slurm needs (resources).
  Returns nothing, but saves the model's response in a file called "[modelname]_response.out", found in the directory where the command was ran.
  If there were any errors with generating the response, they will be found in the file with the same name as the response, with a .log in the end.
  """

  ensureOllamaServerRunsOnSlurm(slurm_params, keep_ollama_server)
  ensureOllamaServerActive()

  url = f"http://{OLLAMA_HOST}:{ollama_server_port}/api/generate"
  payload = json.dumps(ollama_params)

  # Model names can contain "/" (e.g. hf.co/...), which breaks file paths
  safe_name = ollama_params["model"].replace("/", "_")
  outfile = os.path.join(os.getcwd(), f"{safe_name}_response.out")

  subprocess.Popen(
    [sys.executable, "-c", RESPONSE_WRITER, url, payload, outfile],
    stdin=subprocess.DEVNULL,
    stdout=subprocess.DEVNULL,
    stderr=open(f"{outfile}.log", "w"),
    start_new_session=True,
  )

  print(f"Submitted the prompt! You'll find the output at {outfile}, or errors at {outfile}.log")