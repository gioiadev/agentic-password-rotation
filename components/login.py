from components.navigate import navigate_to_login_page, evaluate_page
from utils.models import Credentials
from utils.observability import observe_login
import asyncio
from utils.models import Task, TasksRun
import logging



async def find_and_fill_login_elements(task: Task, run: TasksRun, credentials: Credentials):
    """
    Helper function during login.

    A dedicated LLM invocation without agent memories determines the login elements, whereas value input is handled by the Chrome Dev Protocol.

    Args:
        credentials: credentials values to use for login

    Returns:
        None
    """

    browser = task.browser
    browser_use_client = run.browser_use_client

    MAX_ATTEMPTS: int = 3

    for field_name in ['username', 'password', 'login/signin/submit']:
        for attempt in range(MAX_ATTEMPTS):
            current_page = await browser.get_current_page()
            field_element = await current_page.get_element_by_prompt(field_name, browser_use_client)

            if field_element:
                match field_name:
                    case 'username':
                        await field_element.fill(credentials.user_name)
                        
                    case 'password':
                        await field_element.fill(credentials.user_password)
                        
                    case 'login/signin/submit':
                        await field_element.click()

                break

    return

    

async def login_with_credentials(task: Task, run: TasksRun, evaluation_mode: bool = False) -> bool:

    """
    Login with one pair of credentials given.

    If evaluation_mode is True, login is attempted with the new password.

    Returns:
        bool: True if login was successful, False otherwise
    """

    if not evaluation_mode:
        credentials = task.true_credentials
    else:
        credentials = Credentials(
        user_name=task.true_credentials.user_name,
        user_password=task.user_new_password,
    )
    browser = task.browser
    llm_client = run.llm_client
    logger = run.logger
    

    
    status = await evaluate_page(browser, llm_client)
    if not status.already_on_login_page and not status.already_logged_in:
        navigated = await navigate_to_login_page(task, run)
        logger.navigation(task.id, "login", navigated.moved_to_page)
        if not navigated.moved_to_page:
            run.logger.error(task.id, "Error finding login page")
            return False

    await find_and_fill_login_elements(task, run, credentials)
    await asyncio.sleep(4) # time to let the page load

    status = await evaluate_page(browser, llm_client)
    if status.already_logged_in:
        return True
    else:
        return False



async def login_with_uncertain_credentials(task: Task, run: TasksRun) -> bool:
    """
    Login with uncertain credentials.
    We try to login with all possible credentials until we find the true credentials or the attempts are exhausted.

    Returns:
        bool: True if login was successful, False otherwise
    """
    
    possible_creds = task.possible_credentials
    browser = task.browser
    llm_client = run.llm_client
    
    
    status = await evaluate_page(browser, llm_client)
    if not status.already_on_login_page and not status.already_logged_in:
        navigated = await navigate_to_login_page(task, run)
        run.logger.navigation(task.id, "login", navigated.moved_to_page)
        if not navigated.moved_to_page:
            run.logger.error(task.id, "Error finding login page")
            return False
    
    for credentials in possible_creds:

        await find_and_fill_login_elements(task, run, credentials)
        await asyncio.sleep(4) # time to let the page load

        status = await evaluate_page(browser, llm_client)
        if status.already_logged_in:
            task.true_credentials = credentials
            return True
            
        task.tested_credentials.append(credentials)
        if not status.already_on_login_page:
            navigated = await navigate_to_login_page(task, run)
            run.logger.navigation(task.id, "login", navigated.moved_to_page)
            if not navigated.moved_to_page:
                run.logger.error(task.id, "Error finding login page")
                return False
    
    return False

@observe_login
async def login(task: Task, run: TasksRun, creds_status: str) -> bool:
    """
    Login component that handles both specific and uncertain credentials.
    """

    if creds_status == "true_creds":
        successfully_logged_in = await login_with_credentials(task, run)
    if creds_status == "possible_creds" or creds_status == "no_creds":
        successfully_logged_in = await login_with_uncertain_credentials(task, run)

    return successfully_logged_in