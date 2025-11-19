# 🚀 MCP Client

A powerful, flexible, and interactive Model Context Protocol (MCP) client built with Python. This client bridges the gap between Large Language Models (via Ollama) and MCP servers, enabling your AI assistant to interact with external tools and data sources seamlessly.

## ✨ Features

- **🔌 Universal MCP Support**: Connect to any standard MCP server (Python, Node.js, etc.) via stdio.
- **💬 Interactive Chat Interface**: robust command-line interface for chatting with your LLM.
- **🛠️ Tool Integration**: Automatically discovers and utilizes tools provided by connected MCP servers.
- **🌊 Streaming Responses**: Real-time response streaming for a fluid user experience.
- **⚙️ Flexible Configuration**: Easily configure models and endpoints via environment variables.
- **🛡️ Robust Error Handling**: Graceful handling of connection drops and API errors.
- **📝 Rich Logging**: Detailed logs for debugging and monitoring client activity.

## 📋 Prerequisites

- **Python 3.12+**
- **[uv](https://github.com/astral-sh/uv)** (Recommended for dependency management)
- **[Ollama](https://ollama.com/)** running locally (or a remote instance)

## 🚀 Getting Started

### 1. Clone the Repository

```bash
git clone <your-repo-url>
cd mcp-client
```

### 2. Install Dependencies

Using `uv` (recommended):
```bash
uv sync
```

Or using pip:
```bash
pip install -r requirements.txt
```

### 3. Configure Environment

Create a `.env` file in the root directory to override defaults:

```env
# Optional: Override defaults
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=gpt-oss:20b
LOG_LEVEL=INFO
```

### 4. Run the Client

You need to provide the command to run the MCP server you want to connect to.

**Example: Connecting to a Python MCP Server**
```bash
uv run python client.py python path/to/server.py
```

**Example: Connecting to a Node.js/Playwright MCP Server**
```bash
uv run python client.py npx -y @playwright/mcp@latest
```

## 🎮 Usage

Once connected, you can interact with the client naturally:

- **Ask Questions**: "What is the weather in Tokyo?" (if using a weather tool)
- **Use Tools**: "Go to google.com and take a screenshot" (if using a browser tool)
- **System Commands**:
  - `clear`: Clear the conversation history.
  - `quit`: Exit the client.

## 🛠️ Configuration Options

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | URL of your Ollama instance |
| `OLLAMA_MODEL` | `gpt-oss:20b` | The LLM model to use |
| `LOG_LEVEL` | `INFO` | Logging verbosity (DEBUG, INFO, WARNING, ERROR) |

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the project
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📄 License

Distributed under the MIT License. See `LICENSE` for more information.
