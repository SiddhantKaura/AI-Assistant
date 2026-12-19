import os
import json
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

CHAT_SESSIONS = os.getenv("CHAT_SESSIONS")


def load_chat(chat_file_path):
    data = {}
    with open(chat_file_path, mode="r", encoding="utf-8") as file:
        data = json.load(file)
    return data


# Save can be for the first time for a chat or it could be the append
def save_chat(path, messages):
    os.makedirs(CHAT_SESSIONS, exist_ok=True)
    if not path:
        filename = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        path = os.path.join(CHAT_SESSIONS, f"{filename}.json")
    title = messages[0]["content"][:30]
    data = {
        "messages": messages,
        "title": title,
        "updatedAt": datetime.now().strftime("%Y-%m-%d_%H-%M-%S"),
    }
    tmp_path = path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp_path, path)
    return path


def list_chats():
    if not os.path.exists(CHAT_SESSIONS):
        return []
    chats = []
    for chat_file_name in os.listdir(CHAT_SESSIONS):
        if not chat_file_name.endswith(".json"):
            continue
        chat_file_path = os.path.join(CHAT_SESSIONS, chat_file_name)
        data = load_chat(chat_file_path)
        if not data:
            print(f"Skipped the file {chat_file_name} as data was null/empty")
            continue
        chats.append(
            {
                "path": os.path.join(CHAT_SESSIONS, chat_file_name),
                "title": data.get("title"),
                "updatedAt": data.get("updatedAt"),
                "count": len(data.get("messages")),
            }
        )
    chats.sort(key=lambda x: x.get("updatedAt", ""), reverse=True)
    return chats


# load_chat(os.path.join(CHAT_SESSIONS, "dummy.json"))
