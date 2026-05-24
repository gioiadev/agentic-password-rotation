from asyncio import Semaphore
import asyncio
import argparse
import logging
from pathlib import Path
from utils.helpers import cleanup_webdriver_cache
from utils.models import TasksRun
from task_executor import run_task
from dotenv import load_dotenv
from utils.helpers import check_host_connection
from utils.observability import initialize_laminar_session



async def main(max_concurrent_tasks: int, config_path: Path) -> None:
    """
    Main execution script to run a tasklist.

    Handles Semaphore execution, calling function run_task from task_executor.py for each task.

    Args:
        max_concurrent_tasks: the maximum number of concurrent tasks, allowing for parallelism.
        config_path: the path to the config file.

    Returns:
        None
    """
    try:

        load_dotenv()
        cleanup_webdriver_cache()

        semaphore = Semaphore(max_concurrent_tasks)
        run = TasksRun(config_path)

        initialize_laminar_session(run.config)

        #preliminar check if all hosts are reachable before run starts
        for task in run.tasks:
            if not check_host_connection(task.host):
                raise ConnectionError(f"Host {task.host} is not reachable")

        
        run.logger.system_start(len(run.tasks), max_concurrent_tasks)


        async def process_with_semaphore(task, run):
            """
            Processes a single task concurrently with semaphore.
            """

            async with semaphore:
                await run_task(task, run)
                        
                    

        all_tasks = []
        for task in run.tasks:
            all_tasks.append(process_with_semaphore(task, run))

        await asyncio.gather(*all_tasks, return_exceptions=True)


    except Exception as e:
        if 'logger' in locals():
            run.logger.error(None, f"Main execution error", e)
        else:
            logging.error(f"Main execution error: {e}")
    
    

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run tasks with configurable concurrency and config file.")
    parser.add_argument(
        "--max-parallel",
        type=int,
        default=12,
        help="Maximum number of concurrent tasks (semaphore size). Default: 12",
    )
    parser.add_argument(
        "--config",
        type=str,
        default="config.yaml",
        help="Path to the YAML config file. Default: config.yaml",
    )
    args = parser.parse_args()

    if args.max_parallel < 1:
        raise ValueError("--max-parallel must be >= 1")

    config_path = Path(args.config)
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    try:
        asyncio.run(main(args.max_parallel, config_path))
    except KeyboardInterrupt:
        print("\nReceived keyboard interrupt, shutting down...")

    
