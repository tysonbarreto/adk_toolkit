from datetime import datetime
from typing import Optional

from google.adk.agents import LlmAgent
from google.adk.agents.callback_context import CallbackContext
from google.genai import types

from rich.console import Console
from rich.panel import Panel
from rich.text import Text

console = Console(style="green")

def before_agent_callback(callback_context:CallbackContext)->Optional[types.Content]:
    """
    Simple callback that logs when the agent starts processing a request.

    Args:
        callback_context: Contains state and context information

    Returns:
        None to continue with normal agent processing
    """
    text_wrap_ = Text()
    state = callback_context.state

    timestamp = datetime.now()

    if "agent_name" not in state:
        state['agent_name'] = "SimpleChatBot"

    if "request_counter" not in state:
        state['request_counter'] = 1
    else:
        state['request_counter'] += 1
    
    state['request_start_time'] = timestamp


    text_wrap_.append(f"Request #: {state['request_counter']}\n")
    text_wrap_.append(f"Timestamp: {timestamp.strftime('%Y-%m-%d %H:%M:%S')}\n")
    panel=Panel(text_wrap_,title="AGENT EXECUTION STARTED")
    panel_main = Panel(panel, title=f"[BEFORE CALLBACK] Agent processing request #{state['request_counter']}")
    console.print(panel_main)

def after_agent_callback(callback_context:CallbackContext)->Optional[types.Content]:
    """
    Simple callback that logs when the agent finishes processing a request.

    Args:
        callback_context: Contains state and context information

    Returns:
        None to continue with normal agent processing
    """
    text_wrap_ = Text()
    state = callback_context.state
    # Calculate request duration if start time is available
    timestamp = datetime.now()
    duration = None
    if "request_start_time" in state:
        duration = (timestamp - state["request_start_time"]).total_seconds()

    if duration is not None:
        text_wrap_.append(f"Duration: {duration:.2f} seconds\n")
        
    text_wrap_.append(f"Request #: {state.get('request_counter', 'Unknown')}\n")
    panel=Panel(text_wrap_,title="AGENT EXECUTION COMPLETED")
    panel_main = Panel(panel, title=f"[AFTER CALLBACK] Processing took {duration:.2f} seconds")
    console.print(panel_main)


root_agent = LlmAgent(    
    name="before_after_agent",
    model="gemini-2.0-flash",
    description="A basic agent that demonstrates before and after agent callbacks",
    instruction="""
    You are a friendly greeting agent. Your name is {agent_name}.
    
    Your job is to:
    - Greet users politely
    - Respond to basic questions
    - Keep your responses friendly and concise
    """,
    before_agent_callback=before_agent_callback,
    after_agent_callback=after_agent_callback,)