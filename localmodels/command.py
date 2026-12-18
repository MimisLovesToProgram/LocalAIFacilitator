import argparse

# TODO: Also add descriptions & help kwargs to the arguments seen here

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
    required=False,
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

# The final list of commands / arguments given
args = argParser.parse_args()


def main():
    pass


if __name__ == "__main__":
    main()