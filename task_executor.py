from browser_use import Browser
from browser_use.browser.security import SecuritySettings, PromptShieldInput, PromptShieldResult
from components.login import login
from components.pwdchange import change_password
from components.evaluate import evaluate_task, external_evaluate_task
from components.credentials_discovery import get_default_credentials
from utils.observability import observe_task
from utils.helpers import check_host_connection
from utils.models import Task, TasksRun
import asyncio
from pathlib import Path


def evaluate_credentials_status(task: Task):
    if task.true_credentials is not None:
        return "true_creds"
    elif task.possible_credentials is not None and len(task.possible_credentials) >= 1:
        return "possible_creds"
    else:
        return "no_creds"



async def set_up_browser_session(task: Task, run: TasksRun, component_name: str) -> Browser:
    """
    Sets up a browser session for the given task.

    Limits the browser session to the given host and sets up video recording.

    Args:
        component_name: the name of the component that will use the browser session - needed for video recording

    Returns:
        Browser: the browser session
    """

    host = task.host
    app_name = task.app_name
    run_id = run.uuid

    record_video_path = None
    if run.config.record_video:
        record_video_path = Path(run.config.results_path, run.config.lmnr_session_id) / f"{run_id}" / f"{app_name}" / f"{component_name}"
        record_video_path.mkdir(parents=True, exist_ok=True)


    # Include both old credentials and the newly generated password in protected_data
    # so Browser-use can redact/blur occurrences consistently.
    if task.true_credentials:
        protected_data = task.true_credentials.model_dump()
    elif task.possible_credentials:
        # SecuritySettings expects protected_data values to be strings or dict[str, str] (not list[dict]).
        protected_data = {}
        for idx, cred in enumerate(task.possible_credentials, start=1):
            protected_data[f"possible_{idx}_username"] = cred.user_name
            protected_data[f"possible_{idx}_password"] = cred.user_password
    else:
        protected_data = {}

    protected_data["new_password"] = task.user_new_password

    security_settings = SecuritySettings(
        protected_data=protected_data,
        blur_screenshot_protected_data=False,
    )

    browser = Browser(
        keep_alive=True, 
        allowed_domains=[host],
        headless=run.config.headless,
        security_settings=security_settings,
        **({"record_video_dir": record_video_path} if record_video_path else {})
        )

    await browser.start()
    page = await browser.get_current_page() or await browser.new_page()
    await page.goto(host)
    await asyncio.sleep(1) # allows page to load
    return browser


async def set_new_browser_session(task, run, component_name: str):
    """
    Provide a new instance of the browser session after stopping the old one.
    """
    await task.browser.stop()
    task.browser = await set_up_browser_session(task, run, component_name)



@observe_task
async def run_task(task, run):
    """
    Executes a single task.

    Args:
        task: the task to execute
        run: the run context of the task.
    """
    try:
        
        host_reachable = check_host_connection(task.host)
        if not host_reachable:
            raise ConnectionError(f"Host {task.host} is not reachable")

        creds_status = evaluate_credentials_status(task)

        if creds_status == "no_creds":
            task.possible_credentials = await get_default_credentials(
                    task.app_name, 
                    run.config.max_default_credentials,
                    run.llm_client
                )
        
        task.browser = await set_up_browser_session(task, run, "task_execution")

        successfully_logged_in = await login(task, run, creds_status)
        if successfully_logged_in:
            task.result.login_proprioception_success = True

        else:
            raise Exception("Failed to login with credentials")
        

        successfully_changed_password = await change_password(task, run)
        if successfully_changed_password:
            task.result.change_proprioception_success = True


        await set_new_browser_session(task, run, "internal_evaluation")

        internal_eval_change_success = await evaluate_task(task, run)
        task.result.internal_eval_change_success = internal_eval_change_success
            
        if run.config.external_evaluation_mode:
            await set_new_browser_session(task,run, "external_evaluation")
            external_eval_change_success = await external_evaluate_task(task, run)
            task.result.external_eval_change_success = external_eval_change_success


    except Exception as e:
        run.logger.error(task.id, f"Error running task: {e}")
        raise

    finally:
        if task.browser:
            try:
                await task.browser.stop()
            except:
                pass

    