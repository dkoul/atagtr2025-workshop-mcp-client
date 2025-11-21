import asyncio
import os
import sys
import logging
from typing import Optional, Dict, Any
from contextlib import AsyncExitStack

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

import httpx
from dotenv import load_dotenv

load_dotenv(override=True)  # load environment variables from .env, overriding existing ones

# Configure logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    datefmt="%H:%M:%S"
)
logger = logging.getLogger("mcp_client")

# Ollama configuration
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "gpt-oss:20b")
SYSTEM_PROMPT = os.getenv("SYSTEM_PROMPT", "You are a helpful assistant.")

class MCPClient:
    def __init__(self):
        # Initialize session and client objects
        self.session: Optional[ClientSession] = None
        self.exit_stack = AsyncExitStack()
        self.http_client = httpx.AsyncClient(timeout=60.0)
        self.conversation_history = []  # Maintain conversation context

    async def connect_to_server(self, server_command: str, *args):
        """Connect to an MCP server"""
        logger.info(f"🔌 Connecting to MCP Server: {server_command}...")

        # Configure server parameters
        server_params = StdioServerParameters(
            command=server_command,
            args=list(args) if args else [],
            env=None
        )
        
        try:
            # Establish connection
            stdio_transport = await self.exit_stack.enter_async_context(
                stdio_client(server_params)
            )
            self.stdio, self.write = stdio_transport
            self.session = await self.exit_stack.enter_async_context(
                ClientSession(self.stdio, self.write)
            )
            
            # Initialize the session
            await self.session.initialize()
            
            # List available tools
            response = await self.session.list_tools()
            tools = response.tools
            
            logger.info(f"✅ Connected to MCP Server!")
            logger.info(f"📋 Available tools ({len(tools)}):")
            for tool in tools[:10]:  # Show first 10 tools
                desc = tool.description[:80] if tool.description and len(tool.description) > 80 else tool.description
                logger.info(f"   - {tool.name}: {desc}...")
            if len(tools) > 10:
                logger.info(f"   ... and {len(tools) - 10} more tools")
            
        except Exception as e:
            logger.error(f"Failed to connect to MCP server: {e}")
            raise

    async def call_ollama(self, messages: list, tools: list = None) -> dict:
        """Call Ollama API with tools support"""
        payload = {
            "model": OLLAMA_MODEL,
            "messages": messages,
            "stream": False, # Default to false for tool calls, overridden for final response
        }

        if tools:
            payload["tools"] = tools
            payload["stream"] = False # Tools cannot be streamed easily
        else:
            payload["stream"] = True

        try:
            if payload["stream"]:
                async with self.http_client.stream(
                    "POST",
                    f"{OLLAMA_BASE_URL}/api/chat",
                    json=payload
                ) as response:
                    response.raise_for_status()
                    async for chunk in response.aiter_lines():
                        if chunk:
                            import json
                            try:
                                data = json.loads(chunk)
                                yield data
                            except json.JSONDecodeError:
                                continue
            else:
                response = await self.http_client.post(
                    f"{OLLAMA_BASE_URL}/api/chat",
                    json=payload
                )
                response.raise_for_status()
                yield response.json()
                
        except httpx.RequestError as e:
            logger.error(f"Ollama API connection error: {e}")
            raise
        except httpx.HTTPStatusError as e:
            logger.error(f"Ollama API status error: {e}")
            raise

    async def process_query(self, query: str):
        """Process a query using Ollama and available tools"""
        # Add user query to conversation history
        self.conversation_history.append({
            "role": "user",
            "content": query
        })

        messages = self.conversation_history.copy()
        
        if SYSTEM_PROMPT:
            messages.insert(0, {"role": "system", "content": SYSTEM_PROMPT})

        try:
            response = await self.session.list_tools()
            available_tools = [{
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.inputSchema
                }
            } for tool in response.tools]
        except Exception as e:
            logger.error(f"Failed to list tools: {e}")
            available_tools = []

        # Initial Ollama API call
        # We need to handle the generator here.
        # If tools are present, we don't stream the first call to check for tool usage.
        
        # Logic:
        # 1. Call Ollama with tools.
        # 2. If tool calls, execute them and loop.
        # 3. If no tool calls, stream the response.
        
        # To simplify, let's modify call_ollama to be more explicit or handle it here.
        # Actually, let's keep call_ollama simple and handle logic here.
        
        # First call - check for tools (no stream)
        try:
            # We force stream=False for the first check to easily parse tool calls
            payload = {
                "model": OLLAMA_MODEL,
                "messages": messages,
                "stream": False,
                "tools": available_tools
            }
            
            response = await self.http_client.post(
                f"{OLLAMA_BASE_URL}/api/chat",
                json=payload
            )
            response.raise_for_status()
            ollama_response = response.json()
            
            message = ollama_response.get("message", {})
            
            # Handle tool calls
            if message.get("tool_calls"):
                # Add assistant message to conversation
                messages.append(message)
                self.conversation_history.append(message)
                
                print(f"\n🤖 Assistant is using tools...")

                for tool_call in message["tool_calls"]:
                    function = tool_call.get("function", {})
                    tool_name = function.get("name")
                    tool_args = function.get("arguments", {})

                    # Execute tool call
                    try:
                        logger.info(f"Executing tool: {tool_name}")
                        result = await self.session.call_tool(tool_name, tool_args)
                        
                        # Add tool result to conversation
                        tool_message = {
                            "role": "tool",
                            "content": str(result.content)
                        }
                        messages.append(tool_message)
                        self.conversation_history.append(tool_message)
                        print(f"  ↳ Tool {tool_name} completed.")
                    except Exception as e:
                        logger.error(f"Tool execution failed: {e}")
                        tool_message = {
                            "role": "tool",
                            "content": f"Error executing tool: {str(e)}"
                        }
                        messages.append(tool_message)
                        self.conversation_history.append(tool_message)

                # Get final response (streamed)
                print("\n🤖 Assistant: ", end="", flush=True)
                full_content = ""
                
                async for chunk in self.call_ollama(messages): # call_ollama defaults to stream=True if no tools passed
                     if isinstance(chunk, dict):
                        msg = chunk.get("message", {})
                        content = msg.get("content", "")
                        if content:
                            print(content, end="", flush=True)
                            full_content += content
                
                print() # Newline after stream
                
                # Add final response to history
                self.conversation_history.append({
                    "role": "assistant",
                    "content": full_content
                })
                
            else:
                # No tool calls, just stream the response
                # But wait, we already got the response in 'ollama_response' (non-streamed) because we asked for tools.
                # If we want to stream, we should have asked for stream=False only if we *knew* there were tools? 
                # No, Ollama doesn't support streaming tool calls well yet.
                # So if we got a text response instead of tool calls, we just print it.
                # OR, we could re-request with stream=True if we really want streaming for simple queries.
                # But that's wasteful.
                # Let's just print what we got if it's not a tool call.
                
                content = message.get("content", "")
                if content:
                    print(f"\n🤖 Assistant: {content}")
                    self.conversation_history.append(message)
                    
        except Exception as e:
            logger.error(f"Error processing query: {e}")
            print(f"\n❌ Error: {str(e)}")

    async def chat_loop(self):
        """Run an interactive chat loop"""
        print("\n🚀 MCP Client Started!")
        print(f"Using Ollama Model: {OLLAMA_MODEL}")
        print("Type your queries, 'clear' to reset context, or 'quit' to exit.")

        while True:
            try:
                query = input("\n👤 You: ").strip()

                if query.lower() == 'quit':
                    break

                if query.lower() == 'clear':
                    self.conversation_history = []
                    print("🧹 Conversation history cleared!")
                    continue
                    
                if not query:
                    continue

                await self.process_query(query)

            except KeyboardInterrupt:
                print("\n\nExiting...")
                break
            except Exception as e:
                logger.error(f"Unexpected error in chat loop: {e}")
                print(f"\n❌ Error: {str(e)}")
    
    async def cleanup(self):
        """Clean up resources"""
        await self.http_client.aclose()
        await self.exit_stack.aclose()

async def main():
    if len(sys.argv) < 2:
        print("Usage: uv run python client.py <server_command> [args...]")
        sys.exit(1)

    client = MCPClient()
    try:
        # Pass command and any additional arguments
        await client.connect_to_server(sys.argv[1], *sys.argv[2:])
        await client.chat_loop()
    except Exception as e:
        logger.critical(f"Fatal error: {e}")
        sys.exit(1)
    finally:
        await client.cleanup()

if __name__ == "__main__":
    asyncio.run(main())