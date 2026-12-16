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
)
chatParser.add_argument(
    "-m",
    "--model",
    type=str,
    required=False,
)
chatParser.add_argument(
    "-t",
    "--temperature",
    type=float,
    default=0.3
)
chatParser.add_argument(
    "--max-tokens",
    type=int,
    required=False,
)

# The stop command subparser
stopParser = command_subparser.add_parser("stop")
stopGroup = stopParser.add_mutually_exclusive_group(required=True) # We require exactly one of the parameters / arguments below
stopGroup.add_argument(
    "-m",
    "--model",
    type=str,
)
stopGroup.add_argument(
    "-a",
    "--all",
    action="store_true"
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
    action="store_true"
)

# The download command subparser
downloadParser = command_subparser.add_parser("download")
downloadParser.add_argument(
    "model",
    type=str
)

# The delete command subparser
deleteParser = command_subparser.add_parser("delete")
deleteParser.add_argument(
    "model",
    type=str
)

# The consumption command subparser
consumptionParser = command_subparser.add_parser("consumption")
consChoiceGroup = consumptionParser.add_mutually_exclusive_group(required=True)
consChoiceGroup.add_argument(
    "-m",
    "--model",
    type=str,
)
consChoiceGroup.add_argument(
    "-c",
    "--chat",
    type=int,
)

# The final list of commands / arguments given
args = argParser.parse_args()


def main():
    pass


if __name__ == "__main__":
    main()