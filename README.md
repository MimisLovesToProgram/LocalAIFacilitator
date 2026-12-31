# LocalAIFacilitator

**A unified CLI for managing AI models using Slurm, Ollama, and the OpenAI API.**

Run, manage, monitor, and interact with AI models on your local infrastructure without manually submitting or managing Slurm jobs.


## Overview

LocalAIFacilitator is a command-line tool designed to simplify the execution and management of local AI models.

It integrates **Slurm** for job scheduling, and **Ollama** & **OpenAI API** for local model management and AI interactions.

## Features

- **Chat with local models:** Run interactive or background-inference AI conversations.
- **Automated job management:** Submit and manage Slurm jobs without manually writing batch scripts or srun commands.
- **Model management:** Download, list, and delete locally available Ollama models.
- **Conversation history:** Browse previous conversations and inspect their contents.
- **Resource monitoring:** Retrieve model and conversation-level consumption metrics. Comparing these metrics against a previously established baseline is also supported.


# Command Reference

The main entry point is `localmodels`.

## 1. Chat

Start a conversation with a locally available AI model.

```bash
localmodels chat [OPTIONS]
```

| Option | Type | Default | Description |
|---|---|---|---|
| `--prompt` | String | Interactive mode | Prompt to submit as a Slurm job to run in the background and get store the output in a .out file |
| `--continue` | Integer | New chat | Show the selected previous chat's message history and continue from there. |
| `--model` | String | First available local model | Model to use for the conversation. |
| `--temperature` | Float | `0.6` | Controls response variability and creativity. |
| `--max-tokens` | Integer | Ollama default | Maximum generation/context token limit, subject to model and Ollama configuration. |

**Execution modes**

- **Background mode:** When `--prompt` is provided, the prompt is submitted in the background. The response is written to `[modelname]_response.out`.
- **Interactive mode:** When `--prompt` is omitted, the conversation runs directly in the terminal.

**Examples**

```bash
# Interactive chat
localmodels chat --model llama3

# Submit a prompt as a Slurm job to run on the background
localmodels chat --model llama3 --prompt "Explain neural networks"

# Customize generation parameters
localmodels chat \
    --model llama3 \
    --prompt "Explain how LLMs work" \
    --temperature 0.5 \
    --max-tokens 2048
```

## 2. Stop

Stop running Slurm jobs associated with models.

```bash
localmodels stop (--model MODEL | --all)
```

Exactly one of the following options must be provided:

| Option | Description |
|---|---|
| `--model MODEL` | Stop the Slurm process associated with the specified model. |
| `--all` | Stop all running model processes managed by LocalAIFacilitator. |

**Examples**

```bash
# Stop a specific model
localmodels stop --model llama3

# Stop all running models
localmodels stop --all
```

## 3. List

Display available models or previous conversations.

```bash
localmodels list [chats] [--detailed]
```

**Default behavior:** Lists locally available Ollama models.

**List conversations:** Use `chats` to display available conversations, including their chat IDs and initial queries.

**Detailed view:** Add `--detailed` to display the complete conversation history.

**Examples**

```bash
# List available models
localmodels list

# List previous conversations
localmodels list chats

# Display complete conversation histories
localmodels list chats --detailed
```

Conversation history is stored in `chats.json`.

## 4. Download

Download a model through Ollama.

```bash
localmodels download MODEL
```

- Downloads the requested model if it is not already available locally.
- Notifies the user if the model is already installed.

**Example**

```bash
localmodels download llama3
```

## 5. Delete

Remove a locally installed Ollama model, or delete a chat from the chat history (if the --chat option is provided).

| Option | Description |
|---|---|
| `model MODEL` | Deletes the model specified, if it can be found on Ollama. |
| `chat CHATID` | Deletes the chat with chat id CHATID if it can be found. |

To delete a model:
```bash
localmodels delete model MODEL
```

- Deletes the specified model if it exists locally.
- Notifies the user if the model cannot be found.

**Example**

```bash
localmodels delete llama3
```

---

To delete a chat:
```bash
localmodels delete chat CHATID
```

- Deletes the chat with the chat id specified.
- Notifies the user if the chat cannot be found.

**Example**

```bash
localmodels delete --chat 1
```

## 6. Consumption

Retrieve resource consumption and performance metrics from model executions and conversations.

```bash
localmodels consumption [OPTIONS]
```

---

### Quick setup to allow for consumption measurements
Make the consumption measurement library used, Zeus, available to the compute nodes by installing it with pip in a filesystem the nodes can also see (often your home directory)

On the login node:
```bash
python3 -m venv ~/energy-env
~/energy-env/bin/pip install zeus
```

This assumes the login and compute nodes have a compatible OS and the same Python installation. If not, create the environment on a compute node instead.

---

Regarding the command's function, two mutually exclusive modes are available:

### Model-level consumption

```bash
localmodels consumption --model MODEL
```

Displays detailed consumption information collected since the model's Slurm process started.

### Chat-level consumption

```bash
localmodels consumption --chat CHAT_ID
```

Retrieves a specific conversation from `chats.json` and displays:

- The original user query.
- The model's response.
- Consumption metrics recorded in the message's additional metadata.
- Baseline comparisons, if a baseline has been configured.

For readability, both queries and responses are truncated to 125 characters.

**Examples**

```bash
# Inspect model consumption
localmodels consumption --model llama3

# Inspect a specific conversation
localmodels consumption --chat 1
```

### Setting the baseline

Setting a consumption baseline to compare measurements is straightforward:

```bash
localmodels consumption --set-baseline
```

This will measure the system's available consumption metrics for the amount of time shown (30s).
It's advisable that you run this when the server is handling a workload as close to the most usual as possible.
This will improve future estimated consumptions of the locally-ran AIs.

## 7. Setdefault

Change the default resource configurations Slurm uses to open new AI computation jobs.

```bash
localmodels setdefault [OPTIONS]
```

| Option | Type | Default | Description |
|---|---|---|---|
| `--nodes` | Integer | `1` | The number of compute nodes used to make the AI computation. |
| `--ntasks` | Integer | `1` | The number of processes (tasks) opened to make the AI computation. |
| `--cpus-per-task` | Integer | `8` | The number of processing units allocated to the AI job. |
| `--mem` | Integer | `32` | The GBs of RAM allocated to the AI. |
| `--gpus` | Integer | `1` | The number of GPUs allocated to the AI job. |
| `--time` | String | `"04:00:00"` | The maximum amount of time the AI job is allowed to run. Formatted "HH:MM:SS". |
| `--alivetime` | Integer | `10` | The number of minutes the AI model loaded for a response stays in memory. |
| `--reset` | Boolean | `False` | A flag to reset every resource to the recommended defaults. |

<br>

## Important Note
It's advisable that you configure Slurm to actually *enforce* the resource limits imposed by localmodels. Otherwise, Ollama can automatically get too many resources and cause freezes in systems with limited resources.

### 1. Edit `/etc/slurm/slurm.conf`

```ini
ProctrackType=proctrack/cgroup
TaskPlugin=task/cgroup,task/affinity
SelectType=select/cons_tres
SelectTypeParameters=CR_Core_Memory
```

In your node definition, set `RealMemory` (in MB) to slightly less than the value reported by `slurmd -C`, leaving room for the OS.

### 2. Create or edit `/etc/slurm/cgroup.conf`

```ini
ConstrainCores=yes
ConstrainRAMSpace=yes
ConstrainSwapSpace=yes
AllowedSwapSpace=0
```

### 3. Restart Slurm

```bash
sudo systemctl restart slurmctld slurmd
```

### 4. Verify

This command should be killed for exceeding its memory limit:

```bash
srun --mem=100M python3 -c "x = bytearray(500*1024*1024)"
```

> **Note:** Limits only apply to processes started inside a Slurm job. If `ollama serve` is already running outside Slurm (e.g. as a systemd service), models run under that server and are **not** limited. Stop it with `sudo systemctl stop ollama` and let the server start within the job. This can also be done through the localmodels command.
