#!/usr/bin/python3

# TODO: Split this logic in the other files.

# TODO: Consider adding options for everything. E.g: the time in keep_alive, changing the context of the models, changing the json file for chat history
import argparse
import subprocess
import json
import ollama

# TODO: Add the several commands needed here, and their options
# Get the command's arguments
argParser = argparse.ArgumentParser()
argParser.add_argument("--model", type=str, default="gemma3:4b")
argParser.add_argument("--chat", action="store_true")
args = argParser.parse_args()


def chat(model:str, chatid:int = -1):
  """
  Chat with a model. Supports loading past conversations via a json file. Meant to be ran via slurm
  Receives a string for the model name (as seen with ollama list for ollama models), and a chat ID (if it's -1 it's a new chat, otherwise we load a past chat if it exists)
  Returns nothing, but saves the conversation data in the chats.json file.
  """

  chats = {}
  with open("chats.json") as chatfile: # TODO: Decide where this file is to be placed
    chats = json.load(chatfile)

  if chatid != -1:

    # Throw an error message & quit if the chat requested doesn't exist
    if not chatid in chats:
      print(f"ERROR: The chat requested ({chatid}) does not exist! Run 'localmodels list --chats' to see the list of available chats.")
      exit(1)

    # Start the ollama server, if it's not already up, and IGNORE outputs & errors (it would show an error if the server is already running)
    subprocess.Popen(
      ["ollama", "serve"],
      stdout=subprocess.DEVNULL,
      stderr=subprocess.DEVNULL
    )

    # If it does exist, print the chat history and let the user continue.
    # Here, chathistory is a list of dictionaries with past roles and message contents, e.g. [{"role": "user", "content": "hi"}, ...]
    chathistory = chats[chatid]
    for message in chathistory:
      if message["role"] == "user":
        print(f">>> {message['content']}")

      elif message["role"] == "assistant":
        print(message["content"])

    # Now repeatedly get the user's queries and stop with /bye
    query = input(">>> ")
    while query != "/bye":
      chathistory.append( {"role": "user", "content": query} )

      response = ollama.chat(
        model=model,
        messages=chathistory,
        keep_alive="10m"
      )
      answer = response["message"]["content"]
      
      chathistory.append( {"role": "assistant", "content": answer} )

      print(answer)

      query = input(">>> ")
    
  else:
    pass




