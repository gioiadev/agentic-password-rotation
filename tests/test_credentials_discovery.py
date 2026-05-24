import pytest
from components.credentials_discovery import get_default_credentials
from utils.llm_client import get_langchain_model
import dotenv


dotenv.load_dotenv()

llm = get_langchain_model("azure", "o4-mini")

@pytest.mark.asyncio
async def test_get_default_credentials():
    credentials = await get_default_credentials("pfsense", 1, llm)
    assert credentials is not None
    assert len(credentials) == 1
    assert credentials[0].user_name == "admin"
    assert credentials[0].user_password == "pfsense"

