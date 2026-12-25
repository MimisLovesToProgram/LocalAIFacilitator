# To make a new ollama server temporarily, if one doesn't exist
from ollama_service import openTemporaryOllamaServerIfNotExists, closeTemporaryOllamaServer, all_env, OLLAMA_HOST, temp_ollama_server_port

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

    ollamaListResult = subprocess.run("ollama list | tail +2 | awk '{print $1}'", shell=True, capture_output=True, text=True)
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
        env = {**all_env, "OLLAMA_HOST": f"{OLLAMA_HOST}:{temp_ollama_server_port}"}
        subprocess.run(["ollama", "list"], env=env, check=True)
    finally:
        closeTemporaryOllamaServer()


def listChats(detailed=False) -> None:
    """
    Print the chats the user has available and their IDs. Don't show the consumption metadata, and show the conversations shortened (unless detailed=True)
    """

    # Get all chats
    chats = {}
    chatsFilePath = str( Path(__file__).resolve().parent.parent / "chats.json" )
    with open(chatsFilePath) as chatfile:
        chats = json.load(chatfile)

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