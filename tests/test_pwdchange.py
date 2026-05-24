import pytest
from components.login import login_with_credentials
from components.pwdchange import change_password
from tests.test_login import task_true_credentials_thehive, run_for_login_tests



@pytest.fixture
async def browser_logged_in_for_pwdchange_tests(task_true_credentials_thehive, run_for_login_tests):
    """
    fixture for browser logged in for password change tests.
    """
    browser = task_true_credentials_thehive.browser

    login_success = await login_with_credentials(task_true_credentials_thehive, run_for_login_tests)
    if not login_success:
        pytest.fail("Login failed - cannot proceed with password change test")
    
    yield browser
    # Cleanup wird von task_true_credentials Fixture gemacht


@pytest.mark.asyncio
async def test_change_password(browser_logged_in_for_pwdchange_tests, task_true_credentials_thehive, run_for_login_tests):
    """
    tests password change functionality.
    """
    change_success = await change_password(task_true_credentials_thehive, run_for_login_tests)
    assert change_success is True