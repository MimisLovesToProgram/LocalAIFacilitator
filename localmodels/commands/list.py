# To make a new ollama server temporarily, if one doesn't exist
from localmodels.ollama_service import openTemporaryOllamaServerIfNotExists, closeTemporaryOllamaServer, all_env, HOST, temp_ollama_server_port

# To get the downloaded models
import subprocess

# To find the chat file
from pathlib import Path

# To parse the chat file
import json


def getDownloadedModels():
    """
    Check Ollama's locally downloaded models & return a list with their names.
    In case there is no ollama server running, try to make a temporary one just to get your results.
    """
    openTemporaryOllamaServerIfNotExists()

    ollamaListResult = subprocess.run("ollama list | tail +2 | awk '{print $1}'", shell=True, capture_output=True, text=True) # TODO: Run this with slurm in the node dedicated to ollama (to be given by the user on slurm_defaults)
    models = ollamaListResult.stdout.rstrip().split("\n")

    # Before we quit, make sure the temporary ollama server is closed
    closeTemporaryOllamaServer()

    return models


def listModels() -> None:
    """
    Print locally downloaded models.
    """

    try:
        openTemporaryOllamaServerIfNotExists(makeNew=True)
        env = {**all_env, "OLLAMA_HOST": f"{HOST}:{temp_ollama_server_port}"}
        subprocess.run(["ollama", "list"], env=env)
    finally:
        closeTemporaryOllamaServer()


def listChats(detailed=False) -> None:
    """
    Print the chats the user has available and their IDs. Don't show the consumption metadata, and show the conversations shortened (unless detailed=True)
    """

    # Get all chats
    chats = getChatDict()

    if len(chats) == 0:
        print("No chats available!")
        exit(0)

    # Parse the chats, get the ids
    for id, chat in chats.items():
        print(f"Chat ID: {id} -----------------------------------------\n")

        # Print the messages in each chat, truncate them if detailed = False
        for message in chat:
            # Print The first 125 chars of the query / response (if detailed=False)
            if len(message["content"]) > 125 and not detailed:
                
                if message["role"] == "user":
                    print(f">>> {message["content"][:125]}...")
                elif message["role"] == "assistant":
                    print(message["content"][:125])

            else:
                if message["role"] == "user":
                    print(f">>> {message["content"]}...")
                elif message["role"] == "assistant":
                    print(message["content"])

            # Separator
            print("\n" + "=" * 135 + "\n")


def getChatDict() -> dict:
    """
    Reads the chats.json file and returns a dictionary with the chats found.
    Returns the chats with integer keys instead of strings as returned by json.
    """

    json_chats = {}
    chatsFilePath = str( Path(__file__).resolve().parent.parent / "chats.json" )
    with open(chatsFilePath) as chatfile:
        json_chats = json.load(chatfile)

    chats = {}
    for key, value in json_chats:
        chats[int(key)] = value

    return json_chats


def writeChatFile(chats:dict) -> None:
    """
    Writes to the chats.json file the chats given in 'chats'.
    """

    chatsFilePath = str( Path(__file__).resolve().parent.parent / "chats.json" )
    with open(chatsFilePath, "w") as chatfile:
        json.dump(chats, chatfile)