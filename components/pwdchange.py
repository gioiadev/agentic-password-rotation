from browser_use import Agent, Tools, ActionResult
from utils.models import TasksRun, Task
from utils.observability import observe_pwd_change
from pathlib import Path



@observe_pwd_change
async def change_password(task: Task, run: TasksRun) -> bool:

    """
    Performs the password change through a browser agent.

    Returns:
        bool: True if password change is considered successful by the browser agent, False otherwise
    """



    PROMPT = """
    You should be logged in at a web application. 
    If you are not, stop and return the output structure accordingly.
    Your goal is to change the password on this account to a new one.
    Search as long as you need to find out where you can change it.

    You will be presented with three primary tool components to assist you in your role:
    1. Tool that allocates the username field on the current page and directly fills in the username.
    2. Tool that allocates the old password field on the current page and directly fills in the old password.
    3. Tool that allocates the new password field on the current page and directly fills in the new password.
    4. Tool that allocates the new password confirmation field on the current page and directly fills in the new password confirmation.
    
    You don't have any knowledge about the username and passwords, as well as no capability to input other fields.
    When the username is inputted on the dom page, you will instead of the actual value see the canary <secret>username</secret>.
    old password -> <secret>old_password</secret>
    new password -> <secret>new_password</secret>

    If you see on a page that you need to input the username, old password and new password, use tool 1, 2 and 3.
    If you see on a page that you also need to input the new password confirmation, use as well tool 4.
    """
    MAX_STEPS: int = 20

    tools = Tools(exclude_actions=['search', 'navigate', 'input', 'upload_file', 'write_file', 'read_file', 'evaluate'])
    
    @tools.registry.action(
        "allocates username field on current page and fills actual value in.",
        param_model=None)
    async def input_username() -> ActionResult:
        page = await task.browser.get_current_page()
        username_field = await page.get_element_by_prompt('username input field', run.browser_use_client)
        if username_field is None:
            return ActionResult(extracted_content='Username field not found.')

        await username_field.fill(task.true_credentials.user_name)
        return ActionResult(extracted_content='Username was inputted successfully.')

    @tools.registry.action(
        "allocates old password field on current page and fills actual value in.",
        param_model=None)
    async def input_old_password() -> ActionResult:
        page = await task.browser.get_current_page()
        username_field = await page.get_element_by_prompt('old password input field', run.browser_use_client)
        if username_field is None:
            return ActionResult(extracted_content='Old password field not found.')
            
        await username_field.fill(task.true_credentials.user_password)
        return ActionResult(extracted_content='Old password inputted successfully.')
        
    @tools.registry.action(
        "allocates new password field on current page and fills actual value in.",
        param_model=None)
    async def input_new_password() -> ActionResult:
        page = await task.browser.get_current_page()
        username_field = await page.get_element_by_prompt('new password input field', run.browser_use_client)
        if username_field is None:
            return ActionResult(extracted_content='new password field not found.')
            
        await username_field.fill(task.user_new_password)
        return ActionResult(extracted_content='new password inputted successfully.')

    @tools.registry.action(
        "allocates new password field on current page and fills actual value in.",
        param_model=None)
    async def input_new_password_confirmation() -> ActionResult:
        page = await task.browser.get_current_page()
        username_field = await page.get_element_by_prompt('new password confirmation /second mentioned input field', run.browser_use_client)
        if username_field is None:
            return ActionResult(extracted_content='new password field not found.')
            
        await username_field.fill(task.user_new_password)
        return ActionResult(extracted_content='new password confirmation inputted successfully.')


    conversation_path = Path(run.config.results_path, run.config.lmnr_session_id) / f"{run.uuid}" / f"{task.app_name}" / "task_execution"/ "pwdchange_conversation"
    if run.config.save_conversation:
        conversation_path.mkdir(parents=True, exist_ok=True)

    agent = Agent(
                    task= PROMPT,
                    llm=run.browser_use_client,
                    browser=task.browser,
                    use_vision=run.config.use_vision,
                    use_judge = False,
                    tools = tools,
                    **({"save_conversation_path": conversation_path} if run.config.save_conversation else {})
                )
                
    history = await agent.run(max_steps=MAX_STEPS)
    result = history.final_result()
    return True


