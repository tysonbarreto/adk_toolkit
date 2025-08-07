from datetime import datetime
from typing import Optional

from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse

from google.adk.agents import LlmAgent
from google.adk.agents.callback_context import CallbackContext
from google.genai import types

from textwrap import shorten

from rich.console import Console
from rich.panel import Panel
from rich.text import Text

import copy

console = Console(style="green")

def before_model_callback(llm_request:LlmRequest, callback_context:CallbackContext)->Optional[LlmResponse]:
    """
    This callback runs before the model processes a request.
    It filters inappropriate content and logs request info.

    Args:
        callback_context: Contains state and context information
        llm_request: The LLM request being sent

    Returns:
        Optional LlmResponse to override model response
    """

    _text_wrap_=Text()
    console = Console(style="green")

    state = callback_context.state
    agent_name = callback_context.agent_name

    last_user_message = ""
    if llm_request.contents and len(llm_request.contents) > 0:
        for content in reversed(llm_request.contents):
            if content.role == 'user' and content.parts and len(content.parts) > 0:
                if hasattr(content.parts[0],'text') and content.parts[0].text:
                    last_user_message = content.parts[0].text
                    break
    _text_wrap_.append(f"Agent: {agent_name}\n")
    if last_user_message:
        _text_wrap_.append(f"User message: {shorten(last_user_message, width=100)}...")

        state['last_user_message']=last_user_message
    else:
        _text_wrap_.append(f"User message: <empty>\n")

    #logic to check and block inappropritate content

    if last_user_message and 'sucks' in last_user_message.lower():
        _text_wrap_.append("=== INAPPROPRIATE CONTENT BLOCKED ===\n",style='orange')
        _text_wrap_.append("Blocked text containing prohibited word: 'sucks'\n",style='orange')
        _text_wrap_.append("[BEFORE MODEL] ⚠️ Request blocked due to inappropriate content",style='orange')

        panel_main = Panel(_text_wrap_, title="MODEL REQUEST STARTED")
        console.print(panel_main)

        return LlmResponse(
            content=types.Content(
                role="model",
                parts=[
                    types.Part(
                        text="I cannot respond to messages containing inappropriate language. "
                            "Please rephrase your request without using words like 'sucks'."
                    )
                ]
            )
        )



    state['model_start_time']=datetime.now()
    _text_wrap_.append("[BEFORE MODEL] ✓ Request approved for processing")
    panel_main = Panel(_text_wrap_, title="MODEL REQUEST STARTED")
    console.print(panel_main)

    return None

def after_model_callback(llm_response:LlmResponse, callback_context:CallbackContext)->Optional[LlmResponse]:
    """
    Simple callback that replaces negative words with more positive alternatives.

    Args:
        callback_context: Contains state and context information
        llm_response: The LLM response received

    Returns:
        Optional LlmResponse to override model response
    """
    _text_wrap_=Text()
    console = Console(style="green")

    if not llm_response or not llm_response.content or not llm_response.content.parts:
        return None
    
    response_text=""
    for part in llm_response.content.parts:
        if hasattr(part,"text") and part.text:
            response_text += part.text

    if not response_text:
        return None
    
    replacements ={
        "problem":"challenge",
        "difficult":"complex"
    }

    modified_text = response_text
    modified = False

    for original, replacement in replacements.items():
        if original in modified_text.lower():
            modified_text = modified_text.replace(original, replacement)
            modified_text = modified_text.replace(
                original.capitalize(), replacement.capitalize()
            )

            modified = True

    if modified:
        _text_wrap_.append("[AFTER MODEL] ↺ Modified response text")

        modified_parts = [copy.deepcopy(part) for part in llm_response.content.parts]
        for i, part in enumerate(modified_parts):
            if hasattr(part,"text") and part.text:
                modified_parts[i].text = modified_text

        console.print(Panel(_text_wrap_, title="[AFTER MODEL] Processing response"))
        return LlmResponse(content=types.Content(role="model",parts=modified_parts))
    
    return None


root_agent = LlmAgent(    
    name="content_filter_agent",
    model="gemini-2.0-flash",
    description="An agent that demonstrates model callbacks for content filtering and logging",
    instruction="""
    You are a helpful assistant.
    
    Your job is to:
    - Answer user questions concisely
    - Provide factual information
    - Be friendly and respectful
    """,
    before_model_callback=before_model_callback,
    after_model_callback=after_model_callback,
    )