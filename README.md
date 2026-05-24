# Multi-Agent Framework for Automated Password Rotation 
A multi-agent system designed to automate password rotation via web interfaces. 
The system represents an instantiation of a more general architecture for automating web-based security operations. 

> [!NOTE]
> This project is currently in maintenance mode and is not actively developed.
> The repository remains available for research and educational purposes.

## Description 
### Architecture 
The system is designed as a multi-agent workflow informed by a systematic threat analysis and incorporates multiple mitigations to address identified risks. 
The overall task is decomposed into sequential agent components, each instrumented with logging and tracing mechanisms to enable auditability and forensic transparency. 

<br> 
<p align="center"> 
<img src="docs/architecture.png" width="500"> 
</p> 

### Implementation Details 
#### Browser Agents 
The framework uses an extended version of [browser-use](https://github.com/needinganewaccountname/browser-use), an open-source browser automation framework. 
Our extended browser-use fork includes additional security-specific features such as enhanced credential handling and support for risks mitigations, such as prompt injection filtering. 
#### Observability and Tracing 
All system operations are instrumented with [Laminar](https://github.com/lmnr-ai/lmnr), an open-source observability platform. This enables comprehensive tracing of task executions, LLM invocations, and component interactions, providing full auditability and forensic transparency. 
In addition, the system optionally provides further internal logging and tracing mechanisms. 
#### Task Management 
Currently, tasks are loaded from tasks.jsonl files. **Important:** This format is intended for demonstration and evaluation purposes only. Storing credentials in plain text files is not suitable for production use. In production deployments, the framework should be integrated directly with password managers to securely retrieve and manage credentials. 

## Quick start 
### Installation 
1. Clone the repository:
```bash
git clone https://github.com/gioiadev/agentic-password-rotation.git
cd agentic-password-rotation
```
2. Create and activate virtual environment:
```bash
python3.12 -m venv .venv
source .venv/bin/activate
```
4. Install dependencies:
```
pip install -r requirements.txt
```
The browser-use dependency will be automatically installed from our GitHub repository.

5. Set environment variables
```
cp .env.example .env
```
Update the .env with your variables 

6. Set configuration variables
```
cp config.example.yaml config.yaml
```
Update the config.yaml file with your settings. Variables are described in the example file. 

7. Define your tasklist
```
cp tasks.example.jsonl tasks.jsonl
```
8. Execute script:
```
python -m framework.main
```


## Respository Structure

```bash
AI-Browser-Agents-in-Cyber-Defence/
│
├── /components/                   # Core task execution components
│   ├── credentials_discovery.py     # Discovers default credentials for web applications where credentials are unknown
│   ├── evaluate.py                  # Validation of task outcome
│   ├── login.py                     # Login functionality
│   ├── navigate.py                  # Navigation utilities
│   └── pwdchange.py                 # Password change functionality
│
├── /utils/                        # Utility modules and shared functionality
│   ├── helpers.py                   # Helper functions (cache cleanup, host connection checks)
│   ├── llm_client.py                # LLM client setup (OpenAI, Azure, Anthropic, BrowserUse supported at the moment)
│   ├── logger.py                    # Framework logger 
│   ├── models.py                    # Models and TaskRun classes 
│   └── observability.py             # Observability and tracing setup (Laminar integration)
│
├── /tests/                        # Test suite for components
│   ├── ...
│
├── /docs/                         # Docs
│   └── ...
│
├── main.py                        # Main entry point - orchestrates task execution with semaphore
├── task_executor.py               # Task execution orchestrator - manages single task execution
├── config.yaml                    # Configuration file (LLM models, paths, observability settings)
├── tasks.jsonl                    # Task definitions in JSONL format
├── requirements.txt               # Python dependencies
└── README.md                      # Project documentation
```
