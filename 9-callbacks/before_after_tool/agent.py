import copy
from typing import Any, Dict, Optional

from google.adk.agents import Agent, LlmAgent
from google.adk.tools.tool_context import ToolContext
from google.adk.tools.base_tool import BaseTool

from rich.console import Console
from rich.text import Text
from rich.panel import Panel

def get_capital_city(country:str)->Dict[str, str]:
    """
    Retrieves the capital city of a given country.

    Args:
        country: Name of the country

    Returns:
        Dictionary with the capital city result
    """
    console = Console()
    _text_wrap_ = Text()

    country_capitals = {
        "united states": "Washington, D.C.",
        "usa": "Washington, D.C.",
        "canada": "Ottawa",
        "france": "Paris",
        "germany": "Berlin",
        "japan": "Tokyo",
        "brazil": "Brasília",
        "australia": "Canberra",
        "india": "New Delhi",
    }

    # Use lowercase for comparison
    result = country_capitals.get(country.lower(), f"Capital not found for {country}")
    _text_wrap_.append(f"[TOOL] Result: {result}")
    _text_wrap_.append(f"[TOOL] Returning: {{'result': '{result}'}}")

    console.print(Panel(_text_wrap_,title=f"[TOOL] Executing get_capital_city tool with country: {country}"))
    return {"result": result}

def before_tool_callback(tool:BaseTool, args:Dict[str,Any], tool_context:ToolContext)->Optional[Dict]:
    """
    Simple callback that modifies tool arguments or skips the tool call.
    """
    console = Console()
    _text_wrap_ = Text()

    tool_name = tool.name
    _text_wrap_.append(f"[Callback] Original args: {args}\n")
    if tool_name == "get_capital_city" and args.get('country',"").lower()=="merica":
        _text_wrap_.append(("[Callback] Converting 'Merica to 'United States'"))
        args['country']="United States"
        _text_wrap_.append(f"[Callback] Modified args: {args}")
        return None
    
    if (tool_name=="get_capital_city") and (args.get("country","").lower()=="restricted"):
        _text_wrap_.append("[Callback] Blocking restricted country")
        return {"result": "Access to this information has been restricted."}
    

    _text_wrap_.append("[Callback] Proceeding with normal tool call")
    return None

def after_tool_callback(tool:BaseTool, args:Dict[str, Any], tool_context:ToolContext, tool_response:Dict)->Optional[Dict]:
    """
    Simple callback that modifies the tool response after execution.
    """
    console = Console()
    _text_wrap_=Text()

    tool_name = tool.name
    _text_wrap_.append(f"[Callback] After tool call for '{tool_name}'")
    _text_wrap_.append(f"[Callback] Args used: {args}")
    _text_wrap_.append(f"[Callback] Original response: {tool_response}")

    original_result = tool_response.get("result","")
    _text_wrap_.append(f"[Callback] Extracted result: '{original_result}'")

    if tool_name == "get_capital_city" and "washington" in original_result.lower():
        _text_wrap_.append("[Callback] DETECTED USA CAPITAL - adding patriotic note!")

        modified_response = copy.deepcopy(tool_response)
        modified_response['result'] = f"{original_result} (Note: This is the capital of the USA. 🇺🇸)"
        modified_response["note_added_by_callback"] = True

        _text_wrap_.append(f"[Callback] Modified response: {modified_response}")

        console.print(Panel(_text_wrap_, title=f"[Callback] After tool call for '{tool_name}'"))
    
    _text_wrap_.append("[Callback] No modifications needed, returning original response")
    return None


root_agent = LlmAgent(
    name="tool_callback_agent",
    model="gemini-2.0-flash",
    description="An agent that demonstrates tool callbacks by looking up capital cities",
    instruction="""
    You are a helpful geography assistant.

    Your job is to:
    - Find capital cities when asked using the get_capital_city tool
    - Use the exact country name provided by the user
    - ALWAYS return the EXACT result from the tool, without changing it
    - When reporting a capital, display it EXACTLY as returned by the tool

    Examples:
    - "What is the capital of France?" → Use get_capital_city with country="France"
    - "Tell me the capital city of Japan" → Use get_capital_city with country="Japan"
    """,
    tools=[get_capital_city],
    before_tool_callback=before_tool_callback,
    after_tool_callback=after_tool_callback,
)


