import asyncio
import nest_asyncio
nest_asyncio.apply()

from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from dotenv import load_dotenv, find_dotenv

from google.adk.runners import Runner
from google.adk.sessions import DatabaseSessionService, InMemorySessionService
from utils import ConfigState
from customer_service_agent.agent import customer_service_agent

load_dotenv(find_dotenv())

console=Console(style='green')

session_service = InMemorySessionService() #DatabaseSessionService(db_url="sqlite:///./customer_support_database.db")

initial_state={
    "user_name":"Jake Frazer",
    "purchased_courses":[],
    "interaction_history":[]
}

async def main_async():
    APP_NAME = "Customer Support"
    USER_ID="aiwithjake"

    existing_sessions = await session_service.list_sessions(
        app_name=APP_NAME,
        user_id=USER_ID
    )
    if existing_sessions and len(existing_sessions.sessions):
        SESSION_ID = existing_sessions.sessions[0]
        console.log(f"Continuing existing session: {SESSION_ID}")
    else:
        new_session = await session_service.create_session(
            app_name=APP_NAME,
            user_id=USER_ID,
            state=initial_state
        )
        SESSION_ID = new_session.id
        console.log(f"Created new session: {SESSION_ID}")

    runner = Runner(
        agent=customer_service_agent,
        app_name=APP_NAME,
        session_service=session_service
    )

    _textwrap_ = Text()

    _textwrap_.append("Welcome to Memory Agent Chat!\n")
    _textwrap_.append("Your reminders will be remembered across conversations.\n")
    _textwrap_.append("Type 'exit' or 'quit' to end the conversation.\n")
    _textwrap_
    panel_=Panel(renderable=_textwrap_, title="Interactive Conversation Loop",style='green')

    console.print(panel_)

    config_state = ConfigState(session_service=session_service,
                               session_id=SESSION_ID,
                               user_id=USER_ID,
                               app_name=APP_NAME)

    while True:
        user_input = input("You: ")
        if user_input.lower() in ["exit", "quit"]:
            console.log("Ending conversation. Your data has been saved to the database.")
            break
        
        # Process the user query through the agent
        await config_state.call_agent_async(runner,user_input)

if __name__=="__main__":
    asyncio.run(main_async())