# Necessary libs
import json
import time
import os
import subprocess
from pathlib import Path

# To read the chats
from localmodels.commands.list import getChatDict

# To get the slurm defaults
from localmodels.commands.setdefault import getDefaultSlurmResources

# To get the default ollama node and job id for the ollama server
from localmodels.ollama_service import ensureOllamaServerRunsOnSlurm, ensureOllamaServerActive, ollama_node_name, ollama_server_ip, ollama_server_slurm_jobid


# If this is changes, run setbaseline to reset the baselines to account for the change in the measurement time here
BASELINE_SECONDS = 30

# One folder above the folder that contains this script
BASELINE_FILE = Path(__file__).resolve().parent.parent / "cons_baseline.json"

NOT_AVAILABLE = "not available" # IMPORTANT! WHEN CHANGING IT HERE, ALSO CHANGE IT IN THE HELPER SCRIPTS!


def set_baseline():
    """Set the consumption baseline. Based on the default ollama node."""

    print(f"Starting a baseline measurement for {BASELINE_SECONDS}s in the default ollama compute node ({ollama_node_name}).\nFor the best accuracy of the consumption command, make sure this baseline is set at a time as close as possible the server's most usual workload")

    # Make a Slurm process to start the ollama server in, and put the measurement there (to get the same gpus as you normally would)
    # Get the default Slurm resources to use
    slurm_defs = getDefaultSlurmResources(["ntasks", "cpus-per-task", "mem", "gpus", "time", "alivetime"])

    # The list of parameters / arguments to pass to the command that will create the Slurm job. These are only used to create the ollama server
    slurmParams = ["srun"]
    slurmParams.append("-w")
    slurmParams.append(ollama_node_name)

    defaultResourceParams = ["--job-name=baseline_ollama_server", "--nodes=1", f"--ntasks={slurm_defs['ntasks']}", f"--cpus-per-task={slurm_defs['cpus-per-task']}", f"--mem={slurm_defs['mem']}G", f"--gres=gpu:{slurm_defs['gpus']}", f"--time={slurm_defs['time']}"]
    slurmParams.extend(defaultResourceParams)
    slurmParams.append("--unbuffered")
    slurmParams.append("bash")
    slurmParams.append("-c")

    cmd = 'hostname -I | cut -d" " -f1; hostname; echo "$SLURM_JOB_ID"; ollama serve > ollama.log 2>&1'
    slurmParams.append(cmd)

    # Start the ollama server and save it's info (ip, hostname, job id), then wait for it to start
    ensureOllamaServerRunsOnSlurm(slurmParams)
    ensureOllamaServerActive(ollama_server_ip)

    # Start measuring on the same job as that ollama server
    baseline_proc = start_measurement()
    time.sleep(BASELINE_SECONDS)
    baseline = stop_measurement(baseline_proc)

    # Before writing, remove the 'time' key we get from the final baseline
    del baseline["time"]

    with open(BASELINE_FILE, "w") as f:
        json.dump(baseline, f, indent=4)


def read_after(proc, prefix):
    """
    Gets 'proc', a process object from subprocess,
    waits for output in stdout,
    and returns what it finds after the 'prefix'
    """

    for line in proc.stdout:
        if line.startswith(prefix):
            return line[len(prefix):].strip()
    raise RuntimeError("meter ended early")


def start_measurement():
    """
    Start the measurement script on the compute node.
    If we have the ollama server's slurm job id, run it as a job step there.
    Otherwise, use the nodename (which is either what was allocated or the default)

    Return the process (slurm's srun).
    """

    # The path to the helper script for the measurement on the compute node
    cons_meter_path = str( Path(__file__).resolve().parent.parent / "command_helper/cons_meter.py" )

    # Get the code from the file
    meter_code = ""
    with open(cons_meter_path) as cons_meter:
        meter_code = cons_meter.read()

    command = ["srun", "--unbuffered"]
    if ollama_server_slurm_jobid:
        # If we have a job id for the server, run this as a new step in the existing job (if hardware is restricted via slurm to jobs you need the measurement to be in the same job)
        command.append(f"--jobid={ollama_server_slurm_jobid}")
        command.append("--overlap")
    else:
        # Otherwise, use the nodename
        command.append("-w")
        command.append(ollama_node_name)

    command.append(os.path.expanduser("~/energy-env/bin/python"))
    command.append("-c")
    command.append(meter_code)

    # Start the process and get the verification that the measurement started (if it didn't a RuntimeError from read_after will pop up)
    proc = subprocess.Popen(
        command,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True
    )
    read_after(proc, "READY")
    return proc


def stop_measurement(proc) -> dict:
    """
    Send the stop signal to the process running the python energy measurement with Zeus on the compute node.
    Then collect the JSON printed, wait for the process to finish and return the dictionary from the JSON.
    """

    proc.stdin.write("stop\n")
    proc.stdin.flush()
    result = json.loads(read_after(proc, "RESULT "))
    proc.wait()
    return result


def stop_and_process_measurement(proc) -> dict:
    """
    Finish measuring the system's consumption. 
    Return a dict with the estimated baseline, and measurements for gpu, cpu and dram, if available.
    When there is no baseline or one metric isn't available, it isn't counted in the estimated consumption.
    """

    current = stop_measurement(proc)
    ai_time = current["time"]

    with open(BASELINE_FILE) as f:
        baseline = json.load(f)

    estimated = 0.0
    for key, value in current.items():
        # Only compare components present in both measurements
        if NOT_AVAILABLE in (value, baseline[key]):
            print(f"WARNING! No baseline or current measurement for '{key}'. Exlucding '{key}' from the estimated AI consumption.")
            print(f"To set a baseline, run 'localmodels consumption setbaseline'. If it still doesn't work, the existing hardware might not expose consumption values for '{key}'.")
            continue

        extra_power = (value / ai_time - baseline[key] / BASELINE_SECONDS) * ai_time
        estimated += extra_power

    # Don't return the "time". Now we just check the inference time from ollama
    del current["time"]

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

    chats = getChatDict()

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