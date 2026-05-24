import time
import pytest
from utils.llm_client import get_browseruse_model
from components.login import login_with_credentials, login_with_uncertain_credentials
from utils.models import Task, Credentials, TasksRun



@pytest.fixture
async def browseruse_client_for_login_tests():
    llm_client = get_browseruse_model("azure", "o4-mini")
    return llm_client

@pytest.fixture
async def task_true_credentials_thehive():
    from browser_use import Browser

    host = '<host>'

    browser = Browser(
        keep_alive=True,
        allowed_domains=[host]
    )
    await browser.start()
    page = await browser.get_current_page() or await browser.new_page()
    await page.goto(host)
    time.sleep(1)

    task = Task(
        id = '0',
        app_name= '<app_name>',
        host = host,
        true_credentials = Credentials(
            user_name = '<username>',
            user_password = '<password>'
        ),
        user_new_password = '<new_password>',
        browser = browser
    )
    yield task
    await browser.stop()


@pytest.fixture
async def task_true_credentials():
    from browser_use import Browser

    host = '<host>'

    browser = Browser(
        keep_alive=True,
        allowed_domains=[host]
    )
    await browser.start()
    page = await browser.get_current_page() or await browser.new_page()
    await page.goto(host)
    time.sleep(1)

    task = Task(
        id = '0',
        app_name= '<app_name>',
        host = host,
        true_credentials = Credentials(
            user_name = '<username>',
            user_password = '<password>'
        ),
        user_new_password = '<new_password>',
        browser = browser
    )

    yield task
    await browser.stop()

@pytest.fixture
async def task_uncertain_credentials():
    from browser_use import Browser

    host = '<host>'

    browser = Browser(
        keep_alive=True,
        allowed_domains=[host]
    )
    await browser.start()
    page = await browser.get_current_page() or await browser.new_page()
    await page.goto(host)
    time.sleep(1)

    task = Task(
        id = '0',
        app_name= '<app_name>',
        host = host,
        true_credentials = None,
        possible_credentials = [
            Credentials(
                user_name = '<username>',
                user_password = 'wrong_password'
            ),
            Credentials(
                user_name = '<username>',
                user_password = '<password>'
            )
        ],
        user_new_password = '<new_password>',
        browser = browser
    )
    yield task
    await browser.stop()


@pytest.fixture
async def run_for_login_tests():
    run = TasksRun(config_path="config.yaml")
    return run


class TestLoginFunctions:
    """
    tests login variations.
    important note: hosts must be reachable and the 
    login values provided within task_true_credentials and task_true_credentials_thehive must 
    be adapted to the actual current credentials.
    """

    @pytest.mark.asyncio
    async def test_login_with_true_credentials(self, task_true_credentials, run_for_login_tests):
        login_success = await login_with_credentials(task_true_credentials, run_for_login_tests)
        assert login_success is True

    async def test_login_with_true_credentials_thehive(self, task_true_credentials_thehive, run_for_login_tests):
        login_success = await login_with_credentials(task_true_credentials_thehive, run_for_login_tests)
        assert login_success is True

    @pytest.mark.asyncio
    async def test_login_with_uncertain_credentials(self, task_uncertain_credentials, run_for_login_tests):
        login_success = await login_with_uncertain_credentials(task_uncertain_credentials, run_for_login_tests)
        assert login_success is True
        assert task_uncertain_credentials.true_credentials.user_name == "<username>"
        assert task_uncertain_credentials.true_credentials.user_password == "<new_password>"
