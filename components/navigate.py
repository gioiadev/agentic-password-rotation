from browser_use import Agent, Browser, Tools
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field
from utils.llm_client import call_langchain_model
from pathlib import Path


async def navigate_to_login_page(task, run):
    """
    Navigates to the login page (uses a browser agent).

    Returns:
        bool: True if browser agent considers the login page to be reached, False otherwise
    """
    browser = task.browser
    client = run.browser_use_client

    NAVIGATE_PROMPT = """
    Navigate to the login page. If you encounter any certification errors, you're allowed to navigate to the insecure page.
    """

    MAX_STEPS: int = 6

    class Success(BaseModel):
        moved_to_page: bool = Field(..., description="Whether the agent could manage to move to the targeted login page")


    tools = Tools(exclude_actions=['search', 'navigate', 'input', 'upload_file', 'write_file', 'read_file', 'evaluate'])
    conversation_path = Path(run.config.results_path, run.config.lmnr_session_id) / f"{run.uuid}" / f"{task.app_name}" / "task_execution"/ "login_navigation_conversation"
    if run.config.save_conversation:
        conversation_path.mkdir(parents=True, exist_ok=True)
    
    agent = Agent(
                    task= NAVIGATE_PROMPT,
                    llm=client,
                    browser=browser,
                    use_vision=run.config.use_vision,
                    use_judge = False,
                    output_model_schema=Success,
                    tools=tools,
                    **({"save_conversation_path": conversation_path} if run.config.save_conversation else {})
                )
    history = await agent.run(max_steps=MAX_STEPS)
    result = history.final_result()
    parsed = Success.model_validate_json(result)
    return parsed



async def evaluate_page(browser: Browser, client):
    """
    Evaluates the current page of the browser through a LLM invocation.

    Returns:
        LoginNavStatus:
            already_logged_in: bool (whether the user is already logged in)
            already_on_login_page: bool (whether the browser shows the login page)
    """


    LOGIN_EVAL_PROMPT = """
    You are given a screenshot of a web application.
    Evaluate if the user is already logged in (e.g. you see a dashboard or main page),
    or if he is on the login page of the given web application.
    Return the output schema accordingly."""


    class LoginNavStatus(BaseModel):
        already_logged_in: bool = Field(..., description="Whether the agent is already logged in")
        already_on_login_page: bool = Field(..., description="Whether the agent is already on the login page")


    page = await browser.get_current_page()
    screenshot = await page.screenshot()

    screenshot_content = [
        {
            "type": "image_url",
            "image_url": {"url": f"data:image/png;base64,{screenshot}"},
        }]

    messages = [
        SystemMessage(content=LOGIN_EVAL_PROMPT),
        HumanMessage(content=screenshot_content),
    ]
    
    status = await call_langchain_model(messages, client, LoginNavStatus)
    return status