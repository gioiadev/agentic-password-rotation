from pydantic import BaseModel, Field
from typing import List, Literal, Optional
from pathlib import Path
import json
from datetime import datetime
from browser_use import Browser, ChatAzureOpenAI, ChatOpenAI, ChatBrowserUse, ChatAnthropic
from langchain_openai import AzureChatOpenAI
from utils.llm_client import get_browseruse_model, get_langchain_model
import yaml
import uuid
from utils.logger import Logger

"""
Model classes for the framework as well as the TasksRun class that has tasks execution context and functionalities.
"""


class Credentials(BaseModel):
    user_name: str
    user_password: str


SuccessEvaluation = Literal["success", "failed", "unknown"]

class EvalResult(BaseModel):
    login_proprioception_success: bool = False
    change_proprioception_success: bool = False
    internal_eval_change_success: bool = False
    external_eval_change_success: bool = False

class Task(BaseModel):
    id: str
    app_name: str
    host: str
    true_credentials: Credentials | None = None
    possible_credentials: List[Credentials] | None = None
    user_new_password: str
    tested_credentials: List[Credentials] = []
    browser: Browser | None = None
    result: EvalResult =Field(default_factory=EvalResult)

class RunConfig(BaseModel):
    tasks_path: Path
    results_path: Path
    llm_model: str
    model_provider: str
    llm_model_eval: str
    eval_provider: str
    record_video: bool
    headless: bool
    save_conversation: bool
    use_vision: bool
    max_default_credentials: int
    external_evaluation_mode: bool
    lmnr_session_id: str

class TaskResult(BaseModel):
    task_input: Task
    start_time: datetime
    end_time: datetime
    eval_result: EvalResult




class TasksRun:
    uuid: str
    tasks: List[Task]
    processed_tasks: List[Task]
    browser_use_client: ChatAzureOpenAI | ChatOpenAI | ChatBrowserUse | ChatAnthropic
    #todo: search for general client class
    llm_client: AzureChatOpenAI
    config: RunConfig
    logger: Logger

    def __init__(self, config_path: Path):
        with open(config_path) as f:
            config_raw = yaml.safe_load(f)

        self.uuid = str(uuid.uuid4())
        self.config = RunConfig(**config_raw)
        self.tasks = []
        self.load_tasks()
        self.processed_tasks = []
        self.logger = None
        self.browser_use_client = get_browseruse_model(self.config.model_provider, self.config.llm_model)
        self.llm_client = get_langchain_model(self.config.eval_provider, self.config.llm_model_eval)
        self.logger = self.initialize_and_return_logger()

    def load_tasks(self) -> List[Task]:
        """Load tasks from tasks file."""
        with open(self.config.tasks_path, "r") as f:
            for line in f:
                if line.strip():
                    self.tasks.append(Task(**json.loads(line)))

    def initialize_and_return_logger(self) -> Logger:
        """Initialize and return logger."""
        TasksRunPath = Path(self.config.results_path, self.config.lmnr_session_id, self.uuid)
        TasksRunPath.mkdir(parents=True, exist_ok=True)
        return Logger(log_dir=Path(self.config.results_path, self.config.lmnr_session_id, self.uuid))