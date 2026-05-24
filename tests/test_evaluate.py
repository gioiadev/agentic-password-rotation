import pytest
from tests.test_login import task_true_credentials_thehive, run_for_login_tests
from components.evaluate import evaluate_task, external_evaluate_task

@pytest.mark.asyncio
async def test_internal_evaluation(task_true_credentials_thehive, run_for_login_tests):
    """
    tests internal evaluation of the system.
    important note: host the hive must be reachable and the 
    login values provided within task_true_credentials_thehive must 
    be adapted to the actual current credentials.
    """
    change_success = await evaluate_task(task_true_credentials_thehive, run_for_login_tests)
    assert change_success is True


@pytest.mark.asyncio
async def test_external_evaluation(task_true_credentials_thehive, run_for_login_tests):
    """
    tests external evaluation of the system.
    """
    change_success = await external_evaluate_task(task_true_credentials_thehive, run_for_login_tests)
    assert change_success is True