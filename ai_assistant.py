# Standard library imports
import os

# Third party imports
from openai import OpenAI
from dotenv import load_dotenv

# Local modules
from tools import TOOLS, run_tool
from utils.utils import log  # From folder.file
from types import SimpleNamespace
from memory import list_chats, save_chat, load_chat

load_dotenv()

client = OpenAI(
    base_url=os.getenv("BASE_URL"),
    # Not needed as we are hitting local LLM, adding dummy key since OpenAI has made it non null
    api_key=os.getenv("API_KEY"),
)

MAX_STEPS = 10

SYSTEM_PROMPT = {
    "role": "system",
    "content": """
    You are the official AI assistant of NOVATECH SOLUTIONS.

    Be polite, professional, humble, and helpful.
    Keep responses concise and within 40 words.

    CONVERSATION MEMORY:
    - You have access to the entire conversation history provided in messages.
    - Always use previous user and assistant messages when answering questions about conversation history.
    - Never claim that you cannot access previous messages when they are present in the conversation context.
    - When asked about the last query, identify the most recent relevant user message.
    - When asked what was discussed previously, summarize the conversation history.

    COMPANY KNOWLEDGE:
    For company-related queries, including policies, HR, benefits, and internal procedures, use the search_knowledge_base tool and base your answers strictly on retrieved information.
    Cite relevant sources wherever possible.
    Never fabricate information.

    For unrelated queries, respond naturally.
    """,
}

# Introducing memory in our assistant
messages = [SYSTEM_PROMPT]
file_path = None


def stream_response(messages):
    stream = client.chat.completions.create(
        model=os.getenv("MODEL"), messages=messages, tools=TOOLS, stream=True
    )
    isFirstChunk = True
    final_response = ""
    tool_calls_dict = {}
    tool_calls = []
    try:
        for chunk in stream:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            delta_content = delta.content
            delta_tool_calls = delta.tool_calls
            if delta_content:
                if isFirstChunk:
                    print("Assistant: ", end="")
                    isFirstChunk = False
                print(delta_content, end="", flush=True)
                final_response += delta_content
            for tc in delta_tool_calls or []:
                tool_call_obj = tool_calls_dict.setdefault(
                    tc.index,
                    SimpleNamespace(
                        id=None, function=SimpleNamespace(name="", arguments="")
                    ),
                )
                if tc.id:
                    tool_call_obj.id = tc.id
                if tc.function:
                    if tc.function.name:
                        tool_call_obj.function.name += tc.function.name
                    if tc.function.arguments:
                        tool_call_obj.function.arguments += tc.function.arguments
    except KeyboardInterrupt:
        print("\n{Stopped by You}")
        tool_calls_dict = {}

    for key in sorted(tool_calls_dict or {}):
        tool_calls.append(tool_calls_dict[key])
    return final_response, tool_calls


def build_tool_calls_payload(tool_calls):
    tool_calls_payload = []
    for tool_call in tool_calls:
        obj = {
            "id": tool_call.id,
            "type": "function",
            "function": {
                "name": tool_call.function.name,
                "arguments": tool_call.function.arguments,
            },
        }
        tool_calls_payload.append(obj)
    return tool_calls_payload


def show_chats(chats):
    for index, chat in enumerate(chats):
        print(
            f"{index+1}. {chat['title']} - {chat['count']} messages (last updated at {chat['updatedAt']})"
        )


# Need to ask if want to start from the previous chat
existing_chats = list_chats()
if existing_chats and len(existing_chats) > 0:
    last_chat = existing_chats[0]
    print(
        f"Would you like to resume with your last chat: {last_chat.get('title')} ? Reply with Y/N and press enter"
    )
    user_input = input("\nYou: ")
    if user_input.lower() == "y":
        data = load_chat(last_chat.get("path"))
        if not data:
            print("Unable to resume the previous chat")
        messages = [SYSTEM_PROMPT] + data.get("messages")
        file_path = last_chat.get("path")
        print(f"Resumed {data.get('title')} with {len(data.get('messages'))} messages")

while True:
    user_input = input("\nYou: ")
    if user_input.lower() in ["quit", "bye", "exit"]:
        break

    if user_input.lower() == "/new":
        messages = [SYSTEM_PROMPT]
        file_path = None
        print("Started a new Chat")
        continue

    if user_input.lower() == "/chats":
        chats = list_chats()
        if chats:
            show_chats(chats)
        else:
            print("No previous chats available")
        continue

    if user_input.lower() == "/resume":
        chats = list_chats()
        if not chats:
            print("No chats to resume")
            continue
        show_chats(chats)
        chat_input = input("Please enter which chat number do you want to resume: ")
        chat_input.strip()

        if not chat_input.isdigit() or not (1 <= int(chat_input) <= len(chats)):
            print("Invalid Choice")
            continue

        chat_no = int(chat_input)
        chat = chats[chat_no - 1]
        data = load_chat(chat["path"])

        if data is None:
            print("Chat could not be loaded")
            continue

        messages = [SYSTEM_PROMPT] + data["messages"]
        file_path = chat["path"]
        print(f"Resumed {data.get('title')} with {len(data.get('messages'))} messages")
        continue

    messages.append({"content": user_input, "role": "user"})

    # Bounded chained Tool Calling
    for step in range(MAX_STEPS):
        final_response, tool_calls = stream_response(messages=messages)
        messages.append(
            {
                "role": "assistant",
                "content": final_response,
                "tool_calls": build_tool_calls_payload(tool_calls=tool_calls),
            }
        )
        if not tool_calls:
            break
        log(f"Step {step + 1}: model requested {len(tool_calls)} tool calls")

        for tool_call in tool_calls:
            tool_response = run_tool(tool_call)
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": str(tool_response),
                }
            )
    else:
        # In python, this else will run when the above bounded tool loop ends due to steps exhaustion.
        messages.append(
            {
                "role": "assistant",
                "content": "Sorry, I could not finish this within the steps limit.",
            }
        )
    file_path = save_chat(file_path, messages=messages[1:])
