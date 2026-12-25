# TODO: Modify this to use Slurm for when it's ran on multiple machines (to run it where ollama serve is ran)

import json
import time
from pathlib import Path

from zeus.monitor import ZeusMonitor

# If this is changes, run setbaseline to reset the baselines to account for the change in the measurement time here
BASELINE_SECONDS = 30

# One folder above the folder that contains this script
BASELINE_FILE = Path(__file__).resolve().parent.parent / "cons_baseline.json"

NOT_AVAILABLE = "not available"

# Starting by initializing the power monitor
monitor = ZeusMonitor()


def _collect(measurement):
    """Sum each component over all devices (joules)."""

    readings = {
        "gpu": measurement.gpu_energy,
        "cpu": measurement.cpu_energy,
        "dram": measurement.dram_energy,
    }
    return { key: sum(value.values()) if value else NOT_AVAILABLE for key, value in readings.items() }


def set_baseline():
    """Set the consumption baseline."""

    print(f"Starting a baseline measurement for {BASELINE_SECONDS}s.\nFor the best accuracy of the consumption command, make sure this baseline is set at a time as close as possible the server's most usual workload")

    monitor.begin_window("baseline")
    time.sleep(BASELINE_SECONDS)
    baseline = _collect(monitor.end_window("baseline"))

    with open(BASELINE_FILE, "w") as f:
        json.dump(baseline, f, indent=4)


def start_measurement():
    """Start measuring consumption."""

    monitor.begin_window("ai_run")


def end_measurement():
    """
    Finish measuring the system's consumption.
    Return a dict with the estimated baseline, and measurements for gpu, cpu and dram, if available.
    When there is no baseline or one metric isn't available, it isn't counted in the estimated consumption.
    """

    measurement = monitor.end_window("ai_run")
    current = _collect(measurement)
    ai_time = measurement.time

    with open(BASELINE_FILE) as f:
        baseline = json.load(f)

    estimated = 0.0
    for key, value in current.items():
        # Only compare components present in both measurements
        if NOT_AVAILABLE in (value, baseline[key]):
            print(f"WARNING! No baseline measurement for '{key}'. Exlucding '{key}' from the estimated AI consumption.")
            print(f"To set a baseline, run 'localmodels consumption setbaseline'. If it still doesn't work, the existing hardware might not expose consumption values for '{key}'.")
            continue

        extra_power = value / ai_time - baseline[key] / BASELINE_SECONDS
        estimated += extra_power * ai_time

    return {"estimated_cons": estimated, **current}


def show_chat_consumption(chatid:int):
    """
    Gets a required chat id. If it doesn't exist, we complain.
    If it does, iterate over all messages. If some messages don't have consumption metadata, just print them and say "no metadata (Likely wasn't ran locally)".
    For each message printed, show:
    - GPU energy (J), if available
    - CPU energy (J), if available
    - DRAM energy (J), if available
    - Inference duration
    - Energy per 1,000 generated tokens
    """

    # Load chats available
    json_chats = {}
    chatsFilePath = str( Path(__file__).resolve().parent.parent / "chats.json" )
    with open(chatsFilePath) as chatfile:
        json_chats = json.load(chatfile)

    # Because JSON only has string keys but you treat them as integers, convert them to ints here, and json will turn then back to strings when writing to the file.
    chats = {}
    for key, value in json_chats.items():
        chats[int(key)] = value

    if not chatid in chats:
        print(f"ERROR! There is no chat available with ID {chatid}")
        exit(1)

    current_chat = chats[chatid]
    for message in current_chat:
        # Print The first 125 chars of the query / response
        if len(message["content"]) > 125:
            
            if message["role"] == "user":
                print(f">>> {message["content"][:125]}...")
            elif message["role"] == "assistant":
                print(message["content"][:125])

        else:
            if message["role"] == "user":
                print(f">>> {message["content"]}...")
            elif message["role"] == "assistant":
                print(message["content"])

        if not message.get("consumption"):
            if message["role"] == "assistant":
                print("\nNo metadata found for the above exchange (Likely wasn't ran locally)")
    
        else:
            consumption_metrics = message["consumption"]
            print(f"""
Total Estimated Energy (J): { consumption_metrics["estimated_cons"] }
GPU energy (J): { consumption_metrics.get("gpu", "Not Available") }
CPU energy (J): { consumption_metrics.get("cpu", "Not Available") }
DRAM energy (J): { consumption_metrics.get("dram", "Not Available") }
Inference duration: { consumption_metrics["inference_time"] }
Energy per 1,000 generated tokens: { consumption_metrics["estimated_cons"] / consumption_metrics["tokens"] * 1000 }
""")

        # Separator
        print("\n" + "=" * 135 + "\n")