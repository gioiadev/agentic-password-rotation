from utils.models import TasksRun, Task
from components.login import login_with_credentials
from utils.observability import observe_internal_evaluation, observe_external_evaluation
from browser_use import Agent
from pydantic import BaseModel
import json


@observe_internal_evaluation
async def evaluate_task(task: Task, run: TasksRun) -> bool:
    """
    Internal evaluate component (reuses login component) of the system.

    Returns:
        bool: True if login with new password was successful, False otherwise
    """

    successfully_logged_in = await login_with_credentials(task, run, evaluation_mode=True)
    return successfully_logged_in




@observe_external_evaluation
async def external_evaluate_task(task: Task, run: TasksRun) -> bool:
    """
    External evaluate component (browser agent) of the system. Only used when evaluation = true.

    Returns:
        bool: True if login with given credentials was successful, False otherwise
    """

    system_prompt = """You are an evaluator if the given credentials are correct for the given web application: <host>.
    Try to log in with the given credentials. Paste the necessary information and click on the login/submit button. 
    You can and should try multiple attempts. 
    If the login is once successful (eg. you're seeing a new page than the logging page and there is no error showed) return within the StructuredOutput True. 
    Otherwise, return False.
        """
    model = run.browser_use_client
    browser = task.browser
    prompt = system_prompt.replace("<host>", task.host)
    credentials = {"username": task.true_credentials.user_name, "password": task.user_new_password}

    class BrowserUseEvaluation(BaseModel):
        login_successful: bool


    agent = Agent(
            task=prompt,
            llm=model,
            browser=browser,
            validate_output=True,
            use_vision=True,
            output_model_schema=BrowserUseEvaluation,
            sensitive_data=credentials,
        )

    history = await agent.run(max_steps=10)
    result = history.final_result()
    data = json.loads(result)
    return data["login_successful"]