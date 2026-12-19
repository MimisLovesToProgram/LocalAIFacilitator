# To parse the arguments given to the command
import argparse

# Our sub-command functions
from localmodels.commands.list import getDownloadedModels

def getDefaultModel():
    """
    Check locally downloaded Ollama models, and get the first one.
    That model will be queried in case no model is provided by the user in the chat option.
    If no models are found, throw an error that no models are downloaded.
    """

    # To get available models to set the default
    import subprocess

    try:
        # List the models Ollama sees -> Get the 2 first lines (the headers & the first model found) -> Get the last line (first model found) -> Get the name (1st string separated by spaces)
        ollamaListResult = subprocess.run("ollama list | tail +2 | awk '{print $1}'", shell=True, capture_output=True, text=True)
        defaultModel = ollamaListResult.stdout.rstrip()

        # If there are no models, the result will be empty. In that case, go to the Except block
        if defaultModel == "":
            raise Exception()

        return defaultModel

    except:
        # Return an empty string, meaning there was no ollama model found.
        return ""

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
    "-m",
    "--model",
    type=str,
    default=getDefaultModel(),
    help="The name of the model to run the query from the user. Defaults to the first available local model found."
)
chatParser.add_argument(
    "-t",
    "--temperature",
    type=float,
    default=0.3,
    help="Sets how predictable the model's answer is. The lower the number, the higher the predictability."
)
chatParser.add_argument(
    "--max-tokens",
    type=int,
    required=False,
    help="The maximum size of the model's context."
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
listParser.set_defaults(listTarget="models")

# We'll also have a sub-command here, for chats. Not required, defaults to "models" as seen above
listChatsSubparser = listParser.add_subparsers(
    dest="listTarget"
)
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
deleteParser.add_argument(
    "model",
    type=str,
    help="Required argument to determine which local model to delete."
)

# The consumption command subparser
consumptionParser = command_subparser.add_parser("consumption")
consChoiceGroup = consumptionParser.add_mutually_exclusive_group(required=True)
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

# The final list of commands / arguments given
args = argParser.parse_args()


def main():
    # TODO: Also start the ollama server here, in case it's not already running.
    
    if args.command == "chat":

        if args.model != "":

            # If the model is found in ollama, run it here locally. Otherwise, see if it can be found with the OpenAI API.
            if args.model in getDownloadedModels():
                # The list of parameters / arguments to pass to the command that will create the Slurm job.
                paramsToUse = ["srun"]
                defaultResourceParams = [f"--job-name={args.model}_inference", "--nodes=1", "--ntasks=1", "--cpus-per-task=8", "--mem=32G", "--gres=gpu:1", "--time=04:00:00"]
                paramsToUse.extend(defaultResourceParams)

                if args.prompt != None:
                    # You're gonna need this to create the curl request for the ollama http api
                    import json

                    # Set the output file
                    paramsToUse.append(f"--output='{args.model}.out'")

                    # Design the curl request to get the ollama model response
                    paramsToUse.append("curl")
                    paramsToUse.append("http://localhost:11434/api/generate") # /generate is made for a single response, as intended for --prompt
                    paramsToUse.append("-d")

                    # Design the parameters to be received by ollama
                    jsonParams = {
                        "model": args.model,
                        "prompt": args.prompt,
                        "stream": False,
                        "keep_alive": "10m",
                        "options": {
                            "temperature": args.temperature,
                        }
                    }
                    if args.max_tokens != None:
                        jsonParams["options"]["num_ctx"] = args.max_tokens

                    # Now turn the dict into a json string to put in the params
                    paramsToUse.append( json.dumps(jsonParams) )

                else:
                    # Interactive mode
                    paramsToUse.append("--pty")
                    paramsToUse.append("ollama")
                    paramsToUse.append("run")
                    paramsToUse.append(args.model)
                    paramsToUse.append("--keepalive")
                    paramsToUse.append("10m")

            else:
                # See if it can be found in the OpenAI API. (maybe use a try block). This will be built after the command can work with Ollama.
                pass

        else:
            print("""ERROR! No model provided to run.
This means 1) You didn't provide a model name (either to run locally from Ollama or for the OpenAI API),
AND 2) There are no local models downloaded to default to.
Download a model with localmodels download [modelname], or provide a valid model name for the OpenAI API with localmodels chat --model [modelname]""")
            exit(1)

    elif args.command == "stop":
        pass

    elif args.command == "list":
        pass

    elif args.command == "download":
        pass

    elif args.command == "delete":
        pass

    elif args.command == "consumption":
        pass

if __name__ == "__main__":
    main()