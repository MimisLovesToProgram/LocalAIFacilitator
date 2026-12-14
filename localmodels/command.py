# TODO: make a main function, add the parser and the arguments you'll accept and call it in an if __name__ == "__main__" (in case it's ran directly)

# TODO: Consider adding options for everything. E.g: the time in keep_alive, changing the context of the models, changing the json file for chat history
import argparse

# TODO: Add the several commands needed here, and their options
argParser = argparse.ArgumentParser()
argParser.add_argument("--model", type=str, default="gemma3:4b")
argParser.add_argument("--chat", action="store_true")
args = argParser.parse_args()
