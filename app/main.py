import argparse
import os
import sys
import json
import subprocess

from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    all_messages: list = [] 

    user_message = {"role": "user", "content": args.p}
    all_messages.append(user_message)

    tools = [       
                {
                
                    "type": "function",
                    "function": {
                        "name": "Read",
                        "description": "Read and return the contents of a file",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "file_path": {
                                    "type": "string",
                                    "description": "The path to the file to read"
                                }
                            },
                            "required": ["file_path"]
                        }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "Write",
                        "description": "Write content to a file",
                        "parameters": {
                            "type": "object",
                            "required": ["file_path", "content"],
                                "properties": {
                                    "file_path": {
                                        "type": "string",
                                        "description": "The path of the file to write to"
                                    },
                                    "content": {
                                        "type": "string",
                                        "description": "The content to write to the file"
                                    }
                                }
                            }
                    }
                },
                {
                "type": "function",
                "function": {
                    "name": "Bash",
                    "description": "Execute a shell command",
                    "parameters": {
                        "type": "object",
                        "required": ["command"],
                        "properties": {
                            "command": {
                                "type": "string",
                                "description": "The command to execute"
                            }
                        }
                    }
                }
                }
            ]
    while True :
        chat = client.chat.completions.create(
            model="anthropic/claude-haiku-4.5",
            messages=all_messages,
            tools = tools
        )

        message = chat.choices[0].message
            
        all_messages.append(message)
        
        if not message.tool_calls:
            if message.content:
                print(message.content, end="")
            break

        for tool_call in message.tool_calls:
                func_name = tool_call.function.name
                func_parameters = json.loads(tool_call.function.arguments)

                tool_result_content = ""
                
                if func_name == "Read":
                    file_path = func_parameters.get("file_path")
                    try:
                        with open(file_path, "r") as file:
                            tool_result_content = file.read()
                    except Exception as e:
                        tool_result_content = f"Error reading file: {e}"
                elif func_name == "Write":
                    file_path = func_parameters.get("file_path")
                    content = func_parameters.get("content")

                    try:
                        with open(file_path, "w") as file:
                            file.write(content)
                        tool_result_content = f"Created the {file_path}"
                    except Exception as e:
                        tool_result_content = f"Error writing file: {e}"

                elif func_name == "Bash":
                    command = func_parameters.get("command")
                    try :
                        result = subprocess.run(
                            command, 
                            shell=True, 
                            capture_output=True, 
                            text=True
                        )

                        if result.returncode == 0:
                            # Command succeeded
                            tool_result_content = result.stdout
                        else:
                            tool_result_content = result.stderr

                    except Exception as e:
                        tool_result_content = f"Execution error: {str(e)}"                
                
                all_messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": tool_result_content
                })


if __name__ == "__main__":
    main()  