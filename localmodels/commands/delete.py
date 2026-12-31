# To make a new ollama server temporarily, if one doesn't exist
from localmodels.ollama_service import ensureOllamaServerActive, HOST, all_env, ollama_server_ip, ollama_node_name

# To delete the models
import subprocess

# To get the list of chats to find which to delete, it it exists. Also a function to write the remaining chats
from localmodels.commands.list import getChatDict, writeChatFile


def delete(target, rmModel=True):
    """
    If rmModel=True, remove a local AI model from the ollama service's models folder (we'll take the model's name in target, being a string).
    Otherwise, deleting the chat with ID target (here it's an int)
    """

    if rmModel:
        # 11434 is the service's default port
        try:
            ensureOllamaServerActive(ollama_server_ip, 11434)
        except RuntimeError:
            print("There is no ollama server running on port 11434, ollama's default. Ask an administrator to start the server with 'sudo systemctl start ollama', then try this again.")
            print("Alternatively, after the server is started, ask them to run 'ollama rm [MODELNAME]' to delete the model without this command.")
            print("This is needed because regular users can't normally write to ollama's default directory to delete models.")
            exit()

        env = {**all_env, "OLLAMA_HOST": f"{HOST}:11434"}
        subprocess.run(["srun", "-w", ollama_node_name, "ollama", "rm", target], env=env, check=True) # TODO: Run this with slurm in the node dedicated to ollama (to be given by the user on slurm_defaults)

    else:
        chats = getChatDict()
        
        if not target in chats:
            print(f"No chat found with ID {target}")
            exit(1)
        else:
            del chats[target]
            writeChatFile(chats)