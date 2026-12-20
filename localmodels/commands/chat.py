# To find the chat file
from pathlib import Path

# To parse the chat file & ollama options
import json

# To run the slurm job for ollama serve
import subprocess

# To query ollama and ask it to use the server you run via slurm
from ollama import Client


def interactiveChat(ollama_params:dict, slurm_params:list, chatid:int = -1) -> None:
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

  # The last parameter in the param list is the dictionary with the parameters to be received by ollama, so get that and use it's data
  ollamaOptions = json.loads(slurm_params[-1])

  # Start the ollama server on Slurm, if it's not running already on Slurm. If it is running outside slurm, kill it & run it on slurm.
  

  if chatid != -1:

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

    # Now repeatedly get the user's queries and stop with /bye. TODO: ALSO ADD THE CONSUMPTION CALLS!
    query = input(">>> ")
    while query != "/bye":
      chathistory.append( {"role": "user", "content": query} )

      # Fill the past messages to ollamaOptions, then write them back to slurm_params
      ollamaOptions["messages"] = chathistory
      slurm_params[-1] = json.dumps(ollamaOptions)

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

      # Fill the past messages (or the first one) to ollamaOptions, then write them back to slurm_params
      ollamaOptions["messages"] = chathistory
      slurm_params[-1] = json.dumps(ollamaOptions)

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
        text = chunk.get("message", {}).get("content", "")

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