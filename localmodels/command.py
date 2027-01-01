# To parse the arguments given to the command
import argparse

# To get available models to set the default
import subprocess

# To load the OpenAI API key when looking for an OpenAI model
from dotenv import load_dotenv

# Used to make sure the time parameter, if given, is valid (if you use it nowhere else, this can be moved in the validate_time function)
import re

# Our sub-command functions
from localmodels.ollama_service import OLLAMA_SERVER_SLURM_JOBNAME, ollama_node_name
from localmodels.commands.chat import interactiveChat, promptGeneration
from localmodels.commands.list import getDownloadedModels, listModels, listChats
from localmodels.commands.setdefault import getDefaultSlurmResources, setDefaultSlurmResources
from localmodels.commands.consumption import show_chat_consumption, set_baseline
from localmodels.commands.download import downloadModel
from localmodels.commands.stop import stopModel
from localmodels.commands.delete import delete


def positive_int(value):
    """
    Used as a filter to certain arguments in argparse, to make sure they are positive (>0) integers.
    """
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"Invalid integer: {value}")

    if number <= 0:
        raise argparse.ArgumentTypeError("Value must be a positive integer (> 0)")

    return number


def validate_time(value):
    pattern = r"^[0-9]{2}:[0-9]{2}:[0-9]{2}$"

    if not re.fullmatch(pattern, value):
        raise argparse.ArgumentTypeError("Time must be formatted as 'HH:MM:SS'")

    return value


# The parsers for arguments, and sub-arguments (commands & their arguments)
argParser = argparse.ArgumentParser()
command_subparser = argParser.add_subparsers(
    dest="command",
    required=True
)

# The chat command subparser
chatParser = command_subparser.add_parser("chat")
chatParser.add_argument(
    "-p",
    "--prompt",
    type=str,
    required=False,
    help="A parameter that receives a prompt text from the user & schedules a Slurm batch for the response to be produced. Without this, the chat is interactive in the user's terminal."
)
chatParser.add_argument(
    "-c",
    "--continue",
    dest="chatid",
    type=int,
    default=-1,
    help="Determines whether to continue a conversation from a previous chat or make a new one. Without this, a new chat starts by default."
)
chatParser.add_argument(
    "-m",
    "--model",
    type=str,
    default="",
    help="The name of the model to run the query from the user. Defaults to the first available local model found."
)
chatParser.add_argument(
    "-t",
    "--temperature",
    type=float,
    default=0.6,
    help="Sets how predictable the model's answer is. The lower the number, the higher the predictability."
)
chatParser.add_argument(
    "--max-tokens",
    type=positive_int,
    required=False,
    help="The maximum size of the model's context."
)
chatParser.add_argument(
    "--keep-ollama-server",
    action="store_true",
    help="If the ollama server isn't running on Slurm, don't try to kill it. However, this may take up too many resources."
)
chatParser.add_argument(
    "--use-any-node",
    action="store_true",
    help="A flag used in case all compute nodes have the same models and ollama so we don't need to run stuff specifically on the default ollama node."
)

# The stop command subparser
stopParser = command_subparser.add_parser("stop")
stopGroup = stopParser.add_mutually_exclusive_group(required=True) # We require exactly one of the parameters / arguments below
stopGroup.add_argument(
    "-m",
    "--model",
    type=str,
    help="The model to stop running."
)
stopGroup.add_argument(
    "-a",
    "--all",
    action="store_true",
    help="A flag to stop all currently running models"
)

# The list command subparser
listParser = command_subparser.add_parser("list")

# We'll also have a sub-command here, for chats. Not required, defaults to "models" as seen above
listChatsSubparser = listParser.add_subparsers(
    dest="listTarget"
)
listParser.set_defaults(listTarget="models")

listChatsParser = listChatsSubparser.add_parser("chats")
listChatsParser.add_argument(
    "-d",
    "--detailed",
    action="store_true",
    help="Print the entire conversations found in the available chats (with nothing shortened)."
)

# The download command subparser
downloadParser = command_subparser.add_parser("download")
downloadParser.add_argument(
    "model",
    type=str,
    help="Required argument to determine which model to download from Ollama."
)

# The delete command subparser
deleteParser = command_subparser.add_parser("delete")
deleteParser.set_defaults(deleteTarget="model")
deleteWhatSubparser = deleteParser.add_subparsers(
    dest="deleteTarget"
)
deleteModelParser = deleteWhatSubparser.add_parser("model")
deleteModelParser.add_argument(
    "model",
    type=str,
    help="Required argument to determine which local model to delete."
)
deleteChatParser = deleteWhatSubparser.add_parser("chat")
deleteChatParser.add_argument(
    "chat",
    type=int,
    help="Required argument to determine which chat to delete."
)

# The consumption command subparser
consumptionParser = command_subparser.add_parser("consumption")
consChoiceGroup = consumptionParser.add_mutually_exclusive_group(required=True)
consChoiceGroup.add_argument(
    "--set-baseline",
    action="store_true",
    help="Measure a baseline for comparing the computer's consumption when the AI runs to the consumption when it doesn't, to attempt to isolate the consumption of the AI."
)
consChoiceGroup.add_argument(
    "-m",
    "--model",
    type=str,
    help="Get a brief of what was the specified model's consumption since the start of it's Slurm process. If a consumption baseline has been set for comparisons, the available data will also be compared to the baseline."
)
consChoiceGroup.add_argument(
    "-c",
    "--chat",
    type=int,
    help="Provided an integer chat ID (found from localmodels list chats), getting the consumption of the model for each response in that chat."
)


# The setdefault command subparser
setdefaultParser = command_subparser.add_parser("setdefault")
setdefaultParser.add_argument(
    "--ntasks",
    type=positive_int,
    help="The number of processes (tasks) opened to make the AI computation."
)
setdefaultParser.add_argument(
    "--cpus-per-task",
    type=int,
    help="The number of processing units allocated to the AI job."
)
setdefaultParser.add_argument(
    "--mem",
    type=positive_int,
    help="The GBs of RAM allocated to the AI."
)
setdefaultParser.add_argument(
    "--gpus",
    type=int,
    help="The number of GPUs allocated to the AI job."
)
setdefaultParser.add_argument(
    "--time",
    type=validate_time,
    help="The maximum amount of time the AI job (ollama serve) is allowed to run. Formatted 'HH:MM:SS'."
)
setdefaultParser.add_argument(
    "--alivetime",
    type=int,
    help="The number of minutes the AI model loaded for a response stays in memory."
)
setdefaultParser.add_argument(
    "--ollama-node",
    type=str,
    help="The name of the node in which users have downloaded models, and therefore should be the one used for listing available models, running them etc."
)
setdefaultParser.add_argument(
    "--reset",
    action="store_true",
    help="A flag to reset every resource to the recommended defaults (leaves the default ollama node intact)."
)

# The final list of commands / arguments given
args = argParser.parse_args()


def main():
    if args.command == "chat":

        # Now that we know we want to chat, get the downloaded model list and set the default to be the 1st one found
        downloadedModels = getDownloadedModels()

        if args.model != "" or len(downloadedModels) > 0:

            # If we have local models but we weren't given one, set the default here to the first downloaded model found
            if args.model == "":
                args.model = downloadedModels[0]

            # If the model is found in ollama, run it here locally. Otherwise, see if it can be found with the OpenAI API.
            if args.model in downloadedModels:

                # Get the default Slurm resources to use
                slurm_defs = getDefaultSlurmResources(["ntasks", "cpus-per-task", "mem", "gpus", "time", "alivetime"])

                # The list of parameters / arguments to pass to the command that will create the Slurm job. These are only used to create the ollama server
                slurmParams = ["srun"]
                if not args.use_any_node:
                    # If we are told to specifically use the default ollama server, run the ollama server there
                    slurmParams.append("-w")
                    slurmParams.append(ollama_node_name)

                defaultResourceParams = [f"--job-name={OLLAMA_SERVER_SLURM_JOBNAME}", "--nodes=1", f"--ntasks={slurm_defs['ntasks']}", f"--cpus-per-task={slurm_defs['cpus-per-task']}", f"--mem={slurm_defs['mem']}G", f"--gres=gpu:{slurm_defs['gpus']}", f"--time={slurm_defs['time']}"]
                slurmParams.extend(defaultResourceParams)
                slurmParams.append("--unbuffered")
                slurmParams.append("bash")
                slurmParams.append("-c")

                cmd = 'hostname -I | cut -d" " -f1; hostname; echo "$SLURM_JOB_ID"; ollama serve > ollama.log 2>&1'
                slurmParams.append(cmd)

                if args.prompt != None:
                    # Single-prompt query

                    # Design the parameters to be received by ollama
                    ollamaParams = {
                        "model": args.model,
                        "prompt": args.prompt,
                        "stream": False,
                        "keep_alive": f"{slurm_defs['alivetime']}m",
                        "options": {
                            "temperature": args.temperature,
                        }
                    }
                    if args.max_tokens != None:
                        ollamaParams["options"]["num_ctx"] = args.max_tokens

                    # Now call the prompt function
                    promptGeneration(ollamaParams, slurmParams, args.keep_ollama_server)

                else:
                    # Interactive mode

                    # Design the parameters to be received by ollama
                    ollamaParams = {
                        "model": args.model,
                        "messages": [], # They will be filled by the chat function below
                        "stream": True,
                        "keep_alive": f"{slurm_defs['alivetime']}m",
                        "options": {
                            "temperature": args.temperature,
                        }
                    }
                    if args.max_tokens != None:
                        ollamaParams["options"]["num_ctx"] = args.max_tokens

                    # Now that you have the command options, use them in a new function to get responses from the model & save the chat
                    interactiveChat(ollamaParams, slurmParams, args.chatid, args.keep_ollama_server)

            else:
                # See if it can be found in the OpenAI API.
                # Set the API key as an environment variable (thats how the OpenAI API know who you are)
                load_dotenv(".env")

                if args.prompt != None:
                    chatParams = {
                        "model": args.model,
                        "input": args.prompt
                    }

                    interactiveChat(chatParams, [], args.chatid, onOpenAI=True)

                else:
                    chatParams = {
                        "model": args.model,
                        "input": []
                    }

                    promptGeneration(chatParams, [], onOpenAI=True)

        else:
            print("""ERROR! No model provided to run.
This means 1) You didn't provide a model name (either to run locally from Ollama or for the OpenAI API),
AND 2) There are no local models downloaded to default to.
Download a model with localmodels download [modelname], or provide a valid model name for the OpenAI API with localmodels chat --model [modelname]""")
            exit(1)

    elif args.command == "stop":
        stopModel(args.model, args.all)

    elif args.command == "list":
        if args.listTarget == "models":
            listModels()

        elif args.listTarget == "chats":
            listChats(args.detailed)

    elif args.command == "download":
        downloadModel(args.model)

    elif args.command == "delete":
        if args.deleteTarget == "model":
            delete(args.model, rmModel=True)
        elif args.deleteTarget == "chat":
            delete(args.chat, rmModel=False)

    elif args.command == "consumption":
        if args.set_baseline:
            set_baseline()

        elif args.chat != None:
            show_chat_consumption(args.chat)

        elif args.model != None:
            pass

    elif args.command == "setdefault":
        # The dictionary containing defaults that have changed
        changed = {}

        # Get what changed & add it to the dict
        if args.ntasks != None:
            changed["ntasks"] = args.ntasks

        if args.cpus_per_task != None:
            changed["cpus-per-task"] = args.cpus_per_task

        if args.mem != None:
            changed["mem"] = args.mem

        if args.gpus != None:
            changed["gpus"] = args.gpus

        if args.time != None:
            changed["time"] = args.time

        if args.alivetime != None:
            changed["alivetime"] = args.alivetime

        if args.ollama_node != None:
            changed["ollama-node"] = args.ollama_node

            # Also get it's IP
            hostname_details = subprocess.run(f"srun -w {args.ollama_node} bash -c 'hostname -I'", shell=True, capture_output=True, text=True)
            changed["ollama-node-ip"] = hostname_details.stdout.split()[0]

        if args.reset:
            changed = {"ntasks": 1, "cpus-per-task": 8, "mem": 32, "gpus": 1, "time": "04:00:00", "alivetime": 10}

        # Call setdefault's function to set the new ones
        setDefaultSlurmResources(changed)

if __name__ == "__main__":
    main()