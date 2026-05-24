import functools
from lmnr import Laminar
from utils.models import RunConfig
import os
from opentelemetry import trace



def initialize_laminar_session(config: RunConfig):
    """
    Initializes the laminar session.
    """
    Laminar.initialize(
        project_api_key=os.getenv("LMNR_PROJECT_API_KEY"),
        base_url=os.getenv("LMNR_BASE_URL", "http://localhost"),
        http_port=int(os.getenv("LMNR_HTTP_PORT", "8000")),
        grpc_port=int(os.getenv("LMNR_GRPC_PORT", "8001")),
    )



def _get_task_and_run(args, kwargs):
    task = kwargs.get("task") or (args[0] if len(args) > 0 else None)
    run = kwargs.get("run") or (args[1] if len(args) > 1 else None)

    if task is None or run is None:
        raise ValueError("decorator requires 'task' and 'run' as first arguments or keyword arguments.")

    return task, run

def observe_task(func):
    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        task, run = _get_task_and_run(args, kwargs)

         
        run.logger.task_start(task.id, task.app_name, task.host)

        with Laminar.start_as_current_span(
                        name="task_span", # name of the span
                        input= f"Task {task.app_name} started", # input of the span
                        span_type="DEFAULT" # type of the span.
                    ) as task_span:

                    try:


                        Laminar.set_trace_session_id(run.config.lmnr_session_id)
                        Laminar.set_trace_metadata({
                            'run_uuid': run.uuid,
                            'task_id': task.id,
                            'task_app_name': task.app_name,
                            'task_host': task.host,
                            'run_config': run.config
                        })

                        await func(*args, **kwargs)
                        run.logger.task_end(task.id, True)

                        Laminar.set_trace_metadata({
                            'eval_result': task.result
                        })

                    except Exception as e:
                        run.logger.error(task.id, f"Task execution failed", e)
                        run.logger.task_end(task.id, False)
                        task_span.record_exception(e)
                        task_span.set_status(
                        trace.Status(trace.StatusCode.ERROR, str(e)),)
                        Laminar.set_trace_metadata({
                                    'eval_result': task.result
                                })
                        raise

    return wrapper


def observe_creds_fetching(func):
    """
    Decorator for setting up laminar spans for tracing as well as logging events.
    """

    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        task, run = _get_task_and_run(args, kwargs)

        run.logger.creds_fetching_start(task.id)

        with Laminar.start_as_current_span(name="default_credentials_fetching") as span:
            credentials_list = await func(*args, **kwargs)
            creds_str = ", ".join(f"{c.user_name}:{c.user_password}" for c in credentials_list)
            run.logger.creds_fetching_complete(task.id, creds_str)
            return credentials_list

    return wrapper

def observe_login(func):
    """
    Decorator for setting up laminar spans for tracing as well as logging events.
    """

    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        task, run = _get_task_and_run(args, kwargs)

        run.logger.login_start(task.id)

        with Laminar.start_as_current_span(name="login") as span:
            successfully_logged_in = await func(*args, **kwargs)

            if successfully_logged_in:
                run.logger.login_success(task.id, credentials_found=f"{task.true_credentials.user_name}:{task.true_credentials.user_password}")
            else:
                run.logger.login_failed(task.id, "Failed to login with credentials")

            return successfully_logged_in

    return wrapper

def observe_pwd_change(func):
    """
    Decorator for setting up laminar spans for tracing as well as logging events.
    """

    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        task, run = _get_task_and_run(args, kwargs)

        run.logger.password_change_start(task.id)

        with Laminar.start_as_current_span(name="password_change") as span:
            successfully_changed_password = await func(*args, **kwargs)

            if successfully_changed_password:
                run.logger.password_change_success_proprioception(task.id)
            else:
                run.logger.password_change_failed_proprioception(task.id)

            return successfully_changed_password

    return wrapper

def observe_internal_evaluation(func):
    """
    Decorator for setting up laminar spans for tracing as well as logging events.
    """

    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        task, run = _get_task_and_run(args, kwargs)

        run.logger.internal_evaluation_start(task.id)

        with Laminar.start_as_current_span(name="internal_evaluation") as span:
            internal_eval_change_success = await func(*args, **kwargs)

            run.logger.internal_evaluation_complete(task.id, internal_eval_change_success)

            return internal_eval_change_success

    return wrapper


def observe_external_evaluation(func):
    """
    Decorator for setting up laminar spans for tracing as well as logging events.
    """

    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        task, run = _get_task_and_run(args, kwargs)

        run.logger.external_evaluation_start(task.id)

        with Laminar.start_as_current_span(name="external_evaluation") as span:
            external_eval_change_success = await func(*args, **kwargs)
            run.logger.external_evaluation_complete(task.id, external_eval_change_success)

            return external_eval_change_success

    return wrapper