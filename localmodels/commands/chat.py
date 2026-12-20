# To find the chat file
from pathlib import Path

# To parse the chat file & ollama options
import json

# To run the slurm job to chat
import subprocess


def interactiveChat(slurm_params:list, chatid:int = -1):
  """
  Chat with a model. Supports loading past conversations via a json file. Creates a Slurm process to run the AI.
  Receives a string for the model name, a list for all the parameters slurm & ollama need (model name, resources etc.),
  and a chat ID (if it's -1 it's a new chat, otherwise we load a past chat if it exists)
  Returns nothing, but saves the conversation data in the chats.json file.
  """

  chats = {}
  chatsFilePath = str( Path(__file__).resolve().parent.parent / "chats.json" )
  with open(chatsFilePath) as chatfile:
    chats = json.load(chatfile)

  if chatid != -1:

    # Throw an error message & quit if the chat requested doesn't exist
    if not chatid in chats:
      print(f"ERROR: The chat requested ({chatid}) does not exist! Run 'localmodels list chats' to see the list of available chats.")
      exit(1)

    # Make sure the Ollama server is running
    subprocess.run("ollama serve", shell=True, capture_output=True)

    # If the chat does exist, print the chat history and let the user continue.
    # Here, chathistory is a list of dictionaries with past roles and message contents, e.g. [{"role": "user", "content": "hi"}, ...]
    chathistory = chats[chatid]
    for message in chathistory:
      if message["role"] == "user":
        print(f">>> {message['content']}")

      elif message["role"] == "assistant":
        print(message["content"])

    # The last parameter in the param list is the dictionary with the parameters to be received by ollama, so get that and use it's data
    ollamaOptions = json.load(slurm_params[-1])

    # Now repeatedly get the user's queries and stop with /bye. TODO: ALSO ADD THE CONSUMPTION CALLS!
    query = input(">>> ")
    while query != "/bye":
      chathistory.append( {"role": "user", "content": query} )

      # Fill the past messages to ollamaOptions
      ollamaOptions["messages"] = chathistory

      # Send the query
      ai_job = subprocess.Popen(
        slurm_params,
        stdout=subprocess.PIPE, # Like capture_output=True for subprocess.run()
        text=True
      )
      response = ""

      # Get & print the response
      for line in ai_job.stdout:
        # Each line is a string with a json dictionary, containing "response" and "done".
        chunk = json.loads(line)
        text = chunk.get("response", "")

        response += text
        print(text, end="", flush=True)

      ai_job.wait()

      # Save the response in the chathistory
      chathistory.append( {"role": "assistant", "content": response} )

      query = input("\n\n>>> ")

    # After finishing, write the new chat history to chats.json
    chats[chatid] = chathistory
    with open(chatsFilePath, "w") as chatfile:
      json.dump(chats, chatfile, indent=4)

  else:
    # This is a new chat. Run the ollama server, and start chatting immediately. Record the chat history and save it in chats.json.
    subprocess.run("ollama serve", shell=True, capture_output=True)

    chathistory = []
    if len(chats) != 0:
      newChatId = list(chats.keys())[-1] + 1 # Take the last chat id and increment it +1
    else:
      newChatId = 0 # If there are no chats, the first chat id is 0.

    # Now repeatedly get the user's queries and stop with /bye. TODO: ALSO ADD THE CONSUMPTION CALLS!
    query = input(">>> ")
    while query != "/bye":
      chathistory.append( {"role": "user", "content": query} )

      # Send the query
      ai_job = subprocess.Popen(
        slurm_params,
        stdout=subprocess.PIPE, # Like capture_output=True for subprocess.run()
        text=True
      )
      response = ""

      # Get & print the response
      for line in ai_job.stdout:
        # Each line is a string with a json dictionary, containing "response" and "done".
        chunk = json.loads(line)
        text = chunk.get("response", "")

        response += text
        print(text, end="", flush=True)

      ai_job.wait()

      # Save the response in the chathistory
      chathistory.append( {"role": "assistant", "content": response} )

      query = input("\n\n>>> ")

    # After finishing, write the new chat history to chats.json
    chats[newChatId] = chathistory
    with open(chatsFilePath, "w") as chatfile:
      json.dump(chats, chatfile, indent=4)