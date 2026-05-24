from browser_use import ChatAzureOpenAI, ChatOpenAI, ChatBrowserUse, ChatAnthropic
from langchain_openai import ChatOpenAI as LCChatOpenAI, AzureChatOpenAI
from langchain_core.language_models.chat_models import BaseChatModel
from dotenv import load_dotenv
import os
import asyncio
import random
from langchain_core.messages import BaseMessage
from pydantic import BaseModel




def get_browseruse_model(model_provider: str, model: str) -> ChatAzureOpenAI | ChatOpenAI | ChatBrowserUse | ChatAnthropic:
    """
    Returns the browser-use LLM model used as browser agent core.

    Supported models:
    - azure: gpt-4.0, o4-mini, llama4
    - openai: o3
    - browseruse: browseruse
    - anthropic: claude-sonnet-4.0

    Args:
        model_provider: the model provider
        model: the model name

    Returns:
        ChatAzureOpenAI | ChatOpenAI | ChatBrowserUse | ChatAnthropic: the browser use model

    """

        

    if model_provider == "azure":
        if model == "gpt-4.0":
            return ChatAzureOpenAI(
                    model=model,
                    azure_endpoint=os.getenv("AZURE_OPENAI_4.0_ENDPOINT", ""),
                    api_key=os.getenv("AZURE_OPENAI_4.0_API_KEY", "")
                )
        elif model == "o4-mini":
            return ChatAzureOpenAI(
                    model=model,
                    azure_endpoint=os.getenv("AZURE_OPENAI_o4-mini_ENDPOINT", ""),
                    api_key=os.getenv("AZURE_OPENAI_o4-mini_API_KEY", ""),
                )
            
        elif model == "llama4":
            endpoint = os.getenv("AZURE_llama4_ENDPOINT", ""),
            return ChatOpenAI(
                base_url = f"{endpoint}",
                api_key=os.getenv("AZURE_llama4_API_KEY", ""),
                model="MA_Llama4Maverick",
            )

        else:
            raise ValueError(f"Unsupported model '{model}' for provider 'azure'. Supported: gpt-4.0, o4-mini, llama4")
    
    elif model_provider == "openai":
        if model == "o3":
            return ChatOpenAI(
                model=model,
                api_key=os.getenv("OPENAI_API_KEY", ""),
            )
        else:
            raise ValueError(f"Unsupported model '{model}' for provider 'openai'. Supported: o3")

    elif model_provider == "browseruse":
        if model == "browseruse":
            return ChatBrowserUse()
        else:
            raise ValueError(f"Unsupported model '{model}' for provider 'browseruse'. Supported: browseruse")

    elif model_provider == "anthropic":
        if model == "claude-sonnet-4-0":
            return ChatAnthropic(
                    model="claude-sonnet-4-0"
            )
        else:
            raise ValueError(f"Unsupported model '{model}' for provider 'anthropic'. Supported: claude-sonnet-4-0")

        
        
    else:
        raise ValueError(f"Invalid model provider: {model_provider}, model: {model}")



def get_langchain_model(model_provider: str, model: str) -> BaseChatModel:
    """
    Returns the langchain LLM model used for dedicated LLM invocations.

    Supported models:
    - azure: gpt-4.0, o4-mini
    - openai: o3

    Args:
        model_provider: the model provider
        model: the model name

    """


    if model_provider == "azure":
            if model == "gpt-4.0":
                return AzureChatOpenAI(
                        model=model,
                        azure_endpoint=os.getenv("AZURE_OPENAI_4.0_ENDPOINT", ""),
                        api_key=os.getenv("AZURE_OPENAI_4.0_API_KEY", "")
                    )
            elif model == "o4-mini":
                return AzureChatOpenAI(
                        model=model,
                        api_version="2024-12-01-preview",
                        azure_endpoint=os.getenv("AZURE_OPENAI_o4-mini_ENDPOINT", ""),
                        api_key=os.getenv("AZURE_OPENAI_o4-mini_API_KEY", ""),
                        temperature=1,  # o4-mini only supports temperature=1
                        ) 
            else:
                raise ValueError(f"Unsupported model '{model}' for provider 'azure'. Supported: gpt-4.0, o4-mini")

    elif model_provider == "openai":
        if model == "o3":
            return LCChatOpenAI(
                model=model,
                api_key=os.getenv("OPENAI_API_KEY", ""),
            )

        else:
            raise ValueError(f"Unsupported model '{model}' for provider 'openai'. Supported: o3")
            

            

async def call_langchain_model(
    messages: list[BaseMessage],
    model, 
    schema,
    max_retries=3, 
    base=1.0
) -> BaseModel:
    """
    Calls the langchain model with provided messages and returns the structured output (schema).

    Args:
        messages: the messages to call the model with
        model: the model to call
        schema: the schema to return
        max_retries: the maximum number of retries
        base: the base for the exponential backoff

    Returns:
        BaseModel | None: the structured output or None

    Raises:
        Exception: if the model call fails
    """

    structured = model.with_structured_output(schema)
    for attempt in range(max_retries):
        try:
            return await structured.ainvoke(messages)

        except Exception as e:
            if attempt == max_retries - 1:
                raise
            # exponential backoff and random jitter to avoid thundering herd problem (anfragen alle gleichzeitig)
            backoff = base * (2 ** attempt) + random.uniform(0, 0.5)
            await asyncio.sleep(backoff)
    return None

