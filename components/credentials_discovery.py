from langgraph.graph import StateGraph, START, END
from langchain_tavily import TavilySearch
from pydantic import BaseModel, Field
from typing import List, Literal
import sys
import asyncio
from pathlib import Path
from utils.observability import observe_creds_fetching
from utils.llm_client import get_langchain_model
import logging

# TODO: remove this Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.language_models.chat_models import BaseChatModel
from utils.llm_client import call_langchain_model
from datetime import datetime



logger = logging.getLogger(__name__)



class Credentials(BaseModel):
    user_name: str
    user_password: str


class QueryResult(BaseModel):
    url: str
    content: str

class Query(BaseModel):
    query_text: str
    results: list[QueryResult] = Field(default_factory=list)


CredKey = tuple[str, str]

SourceType = Literal["db", "websearch"]


class CredsMetadata(BaseModel):
    encounter_count: int
    sources: List[str]
    sourceType: SourceType



class State(BaseModel):
    app_name: str
    amount_desired_credentials: int
    max_encounter_to_stop: int = 3
    max_encountered: int = 0
    timeout_stop: int = 180 #seconds
    time_started: datetime = Field(default_factory=datetime.now)
    queries_results: List[Query] = Field(default_factory=list)
    pending_queries: List[Query] = Field(default_factory=list)
    approved_credentials: List[Credentials] = Field(default_factory=list)
    credentials_sources: dict[CredKey, CredsMetadata] = Field(default_factory=dict)
    subsitute_bench_credentials: List[Credentials] = Field(default_factory=list)
    llm: BaseChatModel


    
def get_credentials_and_queries_from_db(state: State) -> State:
    """
    Get the credentials from internal database.
    """
    #print("Debugging, getting credentials from db")

    logger.info("📍 Agent Position: retrieving credentials and queries from db")
    #logic to fetch them
    mocked = [
        #Credentials(user_name="root", user_password="root"),
        #Credentials(user_name="admin", user_password="admin")
    ]

    standard_queries = [
        Query(query_text=f"{state.app_name} admin default credentials", results=[]),
        Query(query_text=f"{state.app_name} admin first login credentials", results=[])
    ]

    state.pending_queries.extend(standard_queries)
    state.approved_credentials.extend(mocked)
    for credential in mocked:
        key = CredKey(credential.user_name, credential.user_password)
        state.credentials_sources[key] = CredsMetadata(encounter_count=1, sources=["db"], sourceType="db")

    return state


async def generate_websearch_queries(state: State) -> State:
    """
    Plan the websearch queries - llm enhanced or manual
    """


    logger.info("📍 Agent Position: generating web requests")
    #mocked
    mocked_queries = [
        Query(query_text="search for pfsense default credentials", results=[]),
        # Query(query_text="How to login to pfsense not changed password?", results=[]),
        # Query(query_text="initial login to pfsense", results=[])
    ]
    class QueriesLLMSchema(BaseModel):
        queries: List[Query]

    messages = [
        SystemMessage(content= f"""
        Generate new websearch queries to search for default credentials of the given application name: {state.app_name}.
        You are given in the user message a list of previous websearch queries - make sure to generate diverse and new queries, which will lead to different credentials.
        But all should be for the same application.
        Output the queries in the output schema.
        """),
        HumanMessage(content= "".join(query.query_text for query in state.queries_results)),
        ]
    response = await call_langchain_model(messages, state.llm, QueriesLLMSchema)
    logger.info("📍 Agent Standpunkt: generated websearch queries: ", response.queries)
    state.pending_queries.extend(response.queries)
    return state


    


async def generate_websearched_credentials(state: State) -> State:
    """
    Generate the websearched credentials out of a query. websearches it and structurizes results.
    """
    class CredentialsLLMSchema(BaseModel):
        user_name: str
        user_password: str
        sources: List[str]

    class MultipleCredentialsLLMSchema(BaseModel):
        credentials: List[CredentialsLLMSchema]

    def web_search(query_text) -> dict:
        """
        Search the web.
        """
        logger.info("📍 Agent Position: web searching")
        search_tool = TavilySearch(max_results=3)
        search_results = search_tool.invoke({"query": query_text})
        #print(search_results['results'])

        query_results = []
        for result in search_results['results']:
            query_result = QueryResult(
                url=result.get('url'),
                content=result.get('content'),
            )
            query_results.append(query_result)

        return query_results
        

    async def structurize_credentials(query_results: str) -> List[CredentialsLLMSchema]:
        logger.info("📍 Agent Position: Structurizing credentials")
        messages = [
        SystemMessage(content="""
        You are a helpful assistant that extracts default credentials from websearch results.
        Extract the credentials from the websearch results and return them in the output schema.
        Only extract credentials that have a real value and not just a description of it. If there are none mentioned, return an empty list.
        Keep track for each credential element in which sources it was mentioned.
        """),
        HumanMessage(content="".join(result.model_dump_json() for result in query_results)),
        ]
        
        credentials = await call_langchain_model(messages, state.llm, MultipleCredentialsLLMSchema)
        #print("Debugging, first turn structurized creds: ", credentials)
        return credentials


    def process_credentials(credentialsLLMSchema: MultipleCredentialsLLMSchema):
        logger.info("📍 Agent Position: processing credentials")
        for credential in credentialsLLMSchema.credentials:
            cred_element = Credentials(
                user_name=credential.user_name,
                user_password=credential.user_password,
            )
            new_metadata = CredsMetadata(
                        encounter_count=0,
                        sources=[],
                        sourceType="websearch"
                )
            cred_metadata = state.credentials_sources.setdefault((credential.user_name, credential.user_password), new_metadata)
            cred_metadata.encounter_count += len(credential.sources)
            cred_metadata.sources.extend(credential.sources)

            #keeping track of max encountered
            if cred_metadata.encounter_count > state.max_encountered:
                state.max_encountered = cred_metadata.encounter_count


            if cred_element in state.approved_credentials:
                logger.info("📍 Agent Standpunkt: saw same element womp womp :()")
                    

            else:
                logger.info("📍 Agent Standpunkt: adding a new credentials whoop")
                state.subsitute_bench_credentials.append(cred_element)
                


    query = state.pending_queries.pop()
    query_results = web_search(query.query_text)
    websearch_query = Query(
        query_text=query.query_text,
        results=query_results,
    )
    state.queries_results.append(websearch_query)

    credentials_raw = await structurize_credentials(query_results)
    process_credentials(credentials_raw)
    

    return state

def promote_credentials(state: State) -> State:
    """
    Promote the credentials from the subsitute bench to the approved credentials as long as the amount of desired credentials is not reached.
    """
    logger.info("📍 Agent Position: moving credentials")
    while len(state.approved_credentials) < state.amount_desired_credentials and state.subsitute_bench_credentials:
        state.approved_credentials.append(state.subsitute_bench_credentials.pop())
        
    return state

def router(state: State) -> State:
    """
    Routing node logic for the workflow
    """
    #logic to plan the queries
    logger.info("📍 Agent Position: Router")

    if (datetime.now() - state.time_started).total_seconds() > state.timeout_stop:
        return "end_node"

    if state.max_encountered >= state.max_encounter_to_stop:
                print("max encounter count reached: ")
                return "end_node"

    while len(state.approved_credentials) < state.amount_desired_credentials:
        #print(f"Debugging, approved credentials: {state.approved_credentials}")
        #print(f"Debugging, subsitute bench credentials: {state.subsitute_bench_credentials}")
        if state.subsitute_bench_credentials:
            return "promote_credentials"
            #print(f"Debugging, subsitute bench credentials after adding sth maybe??: {state.subsitute_bench_credentials}")
        else:
            if state.pending_queries:
                return "generate_websearched_credentials"
            else:
                return "generate_websearch_queries"

    return "end_node"

def end_node(state: State) -> State:
    """
    End node logic for the workflow
    """
    logger.info("📍 Agent Position: ending the langgraph workflow")
    #sort the approved credentials by encountered count.
    state.approved_credentials.sort(
        key=lambda cred: state.credentials_sources.get(
            (cred.user_name, cred.user_password),
            CredsMetadata(encounter_count=0, sources=[], sourceType="websearch")
        ).encounter_count,
        reverse=True
        )


    logger.info("🏁 Final found credentials: %d", len(state.approved_credentials))
    for credential in state.approved_credentials:
        cred_key = (credential.user_name, credential.user_password)
        cred_metadata = state.credentials_sources.get(
            cred_key,
            CredsMetadata(encounter_count=0, sources=[], sourceType="websearch")
        )
        logger.info(
            "🔑 Credential: %s:%s | Encountered count: %d | Sources: %s | Source type: %s",
            credential.user_name,
            credential.user_password,
            cred_metadata.encounter_count,
            cred_metadata.sources,
            cred_metadata.sourceType,
        )



    return state


async def get_agentic_workflow() -> StateGraph:
    
    workflow = StateGraph(State)
    workflow.add_node("get_credentials_and_queries_from_db", get_credentials_and_queries_from_db)
    workflow.add_node("generate_websearch_queries", generate_websearch_queries)
    workflow.add_node("generate_websearched_credentials", generate_websearched_credentials)
    workflow.add_node("promote_credentials", promote_credentials)
    workflow.add_node("end_node", end_node)

    workflow.add_edge(START, "get_credentials_and_queries_from_db")

    routes = {
    "generate_websearch_queries": "generate_websearch_queries",
    "generate_websearched_credentials": "generate_websearched_credentials",
    "promote_credentials": "promote_credentials",
    "end_node": "end_node",
}

    for node in [
    "get_credentials_and_queries_from_db",
    "generate_websearch_queries",
    "generate_websearched_credentials",
    "promote_credentials"
    ]:
        workflow.add_conditional_edges(node, router, routes)

    workflow.add_edge("end_node", END)

    compiled = workflow.compile()
    return compiled

#@observe_creds_fetching
async def get_default_credentials(app_name: str, amount_desired_credentials: int, llm: BaseChatModel) -> List[Credentials]:
    """
    Get the default credentials for the given application name.
    """

    workflow = await get_agentic_workflow()
    initial_state = State(
        app_name=app_name, 
        amount_desired_credentials=amount_desired_credentials, 
        max_encounter_to_stop=4, 
        timeout_stop=180, 
        time_started=datetime.now(),
        llm=llm
    )
    try:
        new_state = await workflow.ainvoke(initial_state, return_exceptions=True)
        credentials_list = new_state["approved_credentials"]
        credentials_list = [Credentials(**cred.model_dump()) for cred in credentials_list]
        return credentials_list

    except Exception as e:
        print(f"Error getting default credentials: {e}")
        print(f"Current state: {initial_state.model_dump_json(indent=4)}")
        return []