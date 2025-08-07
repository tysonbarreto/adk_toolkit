from datetime import datetime
from dataclasses import dataclass
from google.genai import types
from google.adk.sessions import DatabaseSessionService, InMemorySessionService
from google.adk.runners import Runner
from google.adk.events import Event
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from textwrap import shorten

console = Console()


# ANSI color codes for terminal output
class Colors:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    UNDERLINE = "\033[4m"

    # Foreground colors
    BLACK = "\033[30m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    WHITE = "\033[37m"

    # Background colors
    BG_BLACK = "\033[40m"
    BG_RED = "\033[41m"
    BG_GREEN = "\033[42m"
    BG_YELLOW = "\033[43m"
    BG_BLUE = "\033[44m"
    BG_MAGENTA = "\033[45m"
    BG_CYAN = "\033[46m"
    BG_WHITE = "\033[47m"

@dataclass
class ConfigState:
    session_service:InMemorySessionService
    app_name:str
    user_id:str
    session_id:str


    async def display_state(self, label:str='Current state')->str | None:
        """Process and display agent response events."""
        try:
            _textwrap_ = Text()
            session = await self.session_service.get_session(
                app_name=self.app_name,
                user_id=self.user_id,
                session_id=self.session_id
            )
            # This is what a state would look like
            # initial_state={
            #             "user_name":"Jake Frazer",
            #             "purchased_courses":[],
            #             "interaction_history":[]
            #         }

            user_name = session.state.get("user_name","Unknown")
            purchased_courses = session.state.get("purchased_courses",[])
            _textwrap_.append(f"👨‍💼 User: {user_name}\n")
            if purchased_courses and any(purchased_courses):
                _textwrap_.append("📚 Courses:\n")
                for course in purchased_courses:
                    if isinstance(course, dict):
                        course_id = course.get("id", "Unknown")
                        purchase_date = course.get("purchase_date", "Unknown date")
                        _textwrap_.append(f"  - {course_id} (purchased on {purchase_date})\n")
                    elif course:  # Handle string format for backward compatibility
                        _textwrap_.append(f"  - {course}\n")
            else:
                _textwrap_.append("📚 Courses: None")

            #add logic for interaction history
            interaction_history = session.state.get("interaction_history",[])
            if interaction_history:
                _textwrap_.append("📝 Interaction History:\n")
                for idx, interaction in enumerate(interaction_history, start=1):
                    if isinstance(interaction, dict):
                        action = interaction.get("action", "interaction")
                        timestamp = interaction.get("timestamp", "unknown time")

                        if action == "user_query":
                            query = interaction.get("query","")
                            _textwrap_.append(f"{idx}. User query at {timestamp}: {query}\n")
                        elif action == "agent_response":
                            agent = interaction.get("agent","unknown")
                            response = interaction.get("response", "")
                            response = shorten(response,width=100)
                            _textwrap_.append(f"{idx}. Agent response at {timestamp}: {response}\n")
                        else:
                            details = ", ".join(f"{k}: {v}" for k,v in interaction.items() if k not in ['action','timestamp'])
                            _textwrap_.append(f"{idx}. {agent} at {timestamp} {(details) if details else ""}\n")
                    else:
                        _textwrap_.append(f"{idx}. {interaction}\n")

            else:
                _textwrap_.append("📝 Interaction History: None\n")

            # Show any additional state keys that might exist
            other_keys = [k for k in session.state.keys() if k not in ["user_name", "purchased_courses", "interaction_history"]]
            if other_keys:
                for key in other_keys:
                    _textwrap_.append(f"{key}. {session.state[key]}\n")
            
            _textwrap_.append(f"-" * (22 + len(label)))
            panel = Panel(renderable=_textwrap_,title=label)
            console.print(panel)

        except Exception as e:
            console.log(f"Error displaying state: {e}")
            raise

    async def update_interaction_history(self, entry:dict):
        """Add an entry to the interaction history in state.

        Args:
            session_service: The session service instance
            app_name: The application name
            user_id: The user ID
            session_id: The session ID
            entry: A dictionary containing the interaction data
                - requires 'action' key (e.g., 'user_query', 'agent_response')
                - other keys are flexible depending on the action type
        """
        try:
            session = await self.session_service.get_session(
                app_name=self.app_name,
                user_id=self.user_id,
                session_id=self.session_id
            )

            # Get current interaction history
            interaction_history:list = session.state.get("interaction_history", [])

            if "timestamp" not in entry:
                entry['timestamp'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            interaction_history.append(entry)
            updated_state = session.state.copy()
            updated_state["interaction_history"] = interaction_history

            #only if its inmemorysessionservice
            await self.session_service.create_session(
                app_name=self.app_name,
                user_id=self.user_id,
                state=updated_state,
                session_id=self.session_id
            )
        except Exception as e:
            console.log(f"Error updating interaction history: {e}")
    
    async def add_user_query_to_history(self, query:str):
        """Add a user query to the interaction history."""
        await self.update_interaction_history(entry=dict(
                                                    [("action", "user_query"),
                                                    ("query",query)]
                                                    )
                                                    )
    
    async def add_agents_response_to_history(self,agent_name:str,response:str):
        """Add a agents query to the interaction history."""
        await self.update_interaction_history(entry=dict(
                                                    [("action", "agent_response"),
                                                    ("agent_name",agent_name),
                                                    ("response",response)]
                                                    )
                                                    )
    
    async def process_agent_response(self, event:Event):
        """Process and display agent response events."""
        console.log(f"Event ID: {event.id}, Author: {event.author}")

        has_specific_part = False
        if event.content and event.content.parts:
            for part in event.content.parts:
                if hasattr(part,'text') and part.text and not part.text.isspace():
                    console.log(f"Text: {part.text.strip()}")
        
        final_response=None
        if not has_specific_part and event.is_final_response():
            if (
            event.content
            and event.content.parts
            and hasattr(event.content.parts[0], "text")
            and event.content.parts[0].text
            ):
                final_response = event.content.parts[0].text.strip()
        else:
            final_response = ("[No text content in final event]")
        
        panel = Panel(final_response, title='Agent Response')

        console.print(panel)
        return final_response

    async def call_agent_async(self, runner:Runner, query:str):
        """Call the agent asynchronously with the user's query."""
        content = types.Content(role="user", parts=[types.Part(text=query)])
        console.log(f"--- Running Query: {query} ---")
        final_response_text = None
        agent_name=None

        await self.display_state("State BEFORE processing")

        try:
            async for event in runner.run_async(user_id=self.user_id, session_id=self.session_id, new_message=content):
                if event.author:
                    agent_name = event.author
                response = await self.process_agent_response(event=event)
                if response:
                    final_response_text = response
        except Exception as e:
            console.log("ERROR during agent run: {e}")
            raise

        if final_response_text and agent_name:
            await self.add_agents_response_to_history(
                agent_name=agent_name,
                response=response
            )

        await self.display_state("State AFTER processing")
        return final_response_text
    

