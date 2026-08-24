# GitHub Issue Analysis Agent

一个基于 **DeepSeek、MCP（Model Context Protocol）、FastAPI 和 Streamlit** 构建的 GitHub Issue 智能分析 Agent。

它可以读取 GitHub Issue，连接本地代码仓库，通过 Agent Tool Calling 自动搜索和阅读相关源码，分析潜在根因，并生成结构化的修改方案、测试计划和风险说明。

分析结果可以保存到 SQLite，进一步转换为开发任务，并在人工确认后创建为新的 GitHub Issue。

---

## ✨ Features

* 🔎 **GitHub Issue 自动分析**

  * 根据 `owner/repository + Issue Number` 获取 Issue
  * 将 Issue 内容作为 Agent 分析上下文

* 🤖 **DeepSeek Agent**

  * 使用 DeepSeek Chat Completion API
  * 支持 Function / Tool Calling
  * 自动决定需要读取哪些文件、搜索哪些代码

* 🔌 **MCP Repository Tools**

  * 通过 MCP Server 暴露本地代码仓库
  * Agent 与 MCP Server 使用 stdio 通信
  * 单次分析过程中复用同一个 MCP 连接

* 📂 **代码仓库分析能力**

  * 列出项目文件
  * 读取源码文件
  * 搜索代码、类名、函数名或错误信息
  * 获取当前 Git Diff

* 🔒 **只读仓库访问**

  * MCP Repository Server 不修改源码
  * 仓库路径经过安全检查，防止目录穿越

* 📊 **结构化分析报告**

  * Issue Summary
  * Related Files
  * Possible Causes
  * Repository Evidence
  * Modification Plan
  * Test Plan
  * Risks / Uncertainties

* 💾 **分析历史**

  * 使用 SQLite 保存分析报告
  * 可以在 Web UI 中查看历史分析

* ✅ **Task Board**

  * 将 Modification Plan 自动转换成开发任务
  * 支持 `todo / in_progress / done`
  * 支持单个删除和按分析批量删除

* 📝 **GitHub Issue Preview**

  * 可以先预览根据开发任务生成的 GitHub Issue
  * Preview 阶段不会对 GitHub 执行写操作

* 🚀 **创建 GitHub Issue**

  * 用户确认后才会调用 GitHub API
  * 支持将开发任务直接发布到目标 GitHub Repository

* 🌐 **Web UI**

  * Streamlit 前端
  * FastAPI 后端
  * 支持 Docker Compose 部署

---

## 🏗 Architecture

```mermaid
flowchart TD
    User[User] --> UI[Streamlit Frontend]

    UI --> API[FastAPI Backend]

    API --> Agent[Issue Analysis Agent]

    Agent --> LLM[DeepSeek API]
    Agent --> Executor[Tool Executor]

    Executor --> GitHubTools[GitHub Tools]
    GitHubTools --> GitHubAPI[GitHub REST API]

    Executor --> MCPClient[MCP Repository Client]

    MCPClient -->|stdio| MCPServer[MCP Repository Server]

    MCPServer --> Repository[Local Git Repository]

    Agent --> Report[Structured Analysis Report]

    Report --> SQLite[(SQLite)]
    Report --> Tasks[Development Tasks]

    Tasks --> Preview[GitHub Issue Preview]
    Preview -->|Explicit Confirmation| GitHubAPI
```

一次 Issue 分析的大致流程为：

```text
GitHub Issue
     │
     ▼
FastAPI
     │
     ▼
IssueAnalysisAgent
     │
     ├── read_issue ─────────────► GitHub API
     │
     └── Repository Tools
              │
              ▼
        MCP Repository Client
              │
            stdio
              │
              ▼
        MCP Repository Server
              │
              ▼
        Local Repository
              │
              ▼
      Structured AnalysisReport
              │
        ┌─────┴─────┐
        ▼           ▼
     SQLite       Tasks
                      │
                      ▼
              GitHub Issue Preview
                      │
                User Confirm
                      │
                      ▼
                 GitHub API
```

---

## 🧰 Tech Stack

| Component   | Technology                |
| ----------- | ------------------------- |
| Language    | Python 3.11               |
| LLM         | DeepSeek                  |
| LLM SDK     | OpenAI Python SDK         |
| Agent       | Custom Tool-Calling Agent |
| MCP         | `mcp` Python SDK          |
| Backend     | FastAPI                   |
| ASGI Server | Uvicorn                   |
| Frontend    | Streamlit                 |
| HTTP Client | HTTPX                     |
| Validation  | Pydantic                  |
| Database    | SQLite + SQLAlchemy       |
| Git         | GitPython                 |
| Code Search | ripgrep (`rg`)            |
| Testing     | pytest                    |
| Container   | Docker / Docker Compose   |

---

## 📁 Project Structure

```text
github-issue-agent/
│
├── app/
│   ├── agent/
│   │   ├── issue_agent.py
│   │   ├── prompts.py
│   │   ├── tool_definitions.py
│   │   └── tool_executor.py
│   │
│   ├── api/
│   │   ├── routers/
│   │   │   ├── analyses.py
│   │   │   └── tasks.py
│   │   └── schemas.py
│   │
│   ├── core/
│   │   ├── config.py
│   │   └── container.py
│   │
│   ├── database/
│   │   ├── database.py
│   │   └── models.py
│   │
│   ├── mcp_client/
│   │   └── repo_client.py
│   │
│   ├── mcp_server/
│   │   ├── repo_service.py
│   │   └── server.py
│   │
│   ├── models/
│   │
│   ├── repositories/
│   │
│   ├── services/
│   │   ├── analysis_service.py
│   │   ├── deepseek_service.py
│   │   ├── github_service.py
│   │   ├── repo_service.py
│   │   └── task_service.py
│   │
│   ├── tools/
│   │
│   ├── utils/
│   │
│   └── main.py
│
├── frontend/
│   ├── api_client.py
│   └── main.py
│
├── data/
│   └── github_issue_agent.db
│
├── tests/
│
├── .env.example
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── init_db.py
├── run_agent.py
├── run_mcp_server.py
└── README.md
```

---

## 🔧 Agent Tools

Agent 可以调用两类工具。

### Repository MCP Tools

#### `list_files`

读取仓库文件结构。

```text
list_files(path=".")
```

适用于 Agent 首先了解项目结构。

#### `read_file`

读取仓库中的 UTF-8 文本文件。

```text
read_file(path="app/main.py")
```

读取操作被限制在指定 Repository Root 内。

#### `search_code`

使用 `ripgrep` 搜索代码：

```text
search_code(keyword="create_app")
```

返回匹配的：

```text
file path
line number
source line
```

#### `get_git_diff`

获取当前仓库尚未提交的 Git Diff：

```text
get_git_diff()
```

---

### GitHub Tools

#### `read_issue`

Agent 可以通过 GitHub REST API 读取指定 Issue。

GitHub Repository 和 Issue Number 由 API 请求传入。

---

## 🔒 Repository Security

Repository MCP Server 被设计为只读服务。

Agent 可以：

```text
List Files
Read Files
Search Code
Read Git Diff
```

但不能通过 MCP 工具直接：

```text
Create Files
Modify Files
Delete Files
Commit Code
Push Code
```

文件访问还会检查最终解析后的路径是否仍位于 Repository Root 中，例如：

```text
../../etc/passwd
```

这样的目录穿越路径会被拒绝。

---

## 📋 Analysis Result

Agent 最终不会只返回一段自由文本，而是生成经过 Pydantic 校验的结构化 `AnalysisReport`。

典型内容包括：

```text
Issue Summary

Related Files
 ├── File
 └── Reason

Possible Causes
 ├── Confidence
 ├── Description
 └── Evidence

Modification Plan
 ├── Order
 ├── File
 ├── Action
 └── Details

Test Plan
 ├── Test Type
 └── Test Description

Risks / Uncertainties
```

这样可以让分析结果进一步被其他功能消费，例如 Task Board 和 GitHub Issue Generator。

---

# 🚀 Getting Started

## 1. Clone Repository

```bash
git clone https://github.com/JENSINy/github-issue-agent.git
cd github-issue-agent
```

---

## 2. Create Virtual Environment

Linux / macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

---

## 3. Install Python Dependencies

```bash
pip install -r requirements.txt
```

---

## 4. Install ripgrep

`search_code` 使用系统命令 `rg`，因此需要安装 ripgrep。

Ubuntu / Debian:

```bash
sudo apt update
sudo apt install ripgrep
```

macOS:

```bash
brew install ripgrep
```

Windows:

```powershell
winget install BurntSushi.ripgrep.MSVC
```

验证：

```bash
rg --version
```

---

## 5. Configure Environment Variables

复制：

```bash
cp .env.example .env
```

Windows:

```powershell
Copy-Item .env.example .env
```

编辑 `.env`：

```env
DEEPSEEK_API_KEY=your_deepseek_api_key
DEEPSEEK_MODEL=deepseek-v4-flash

GITHUB_TOKEN=your_github_token
```

### `DEEPSEEK_API_KEY`

必填。

Agent 初始化时需要 DeepSeek API Key。

### `DEEPSEEK_MODEL`

可选。

当前默认值：

```text
deepseek-v4-flash
```

### `GITHUB_TOKEN`

读取公开 Repository 的 Issue 时不一定需要 Token。

如果需要：

* 访问需要认证的 GitHub 资源
* 提高 API Rate Limit
* 创建 GitHub Issue

则需要配置有效的 `GITHUB_TOKEN`。

特别是创建 GitHub Issue 时，没有 Token 会直接失败。

---

# ▶️ Run Locally

推荐分别启动 FastAPI 后端和 Streamlit 前端。

## Start Backend

在项目根目录执行：

```bash
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Backend:

```text
http://127.0.0.1:8000
```

Health Check:

```text
http://127.0.0.1:8000/health
```

FastAPI Swagger:

```text
http://127.0.0.1:8000/docs
```

---

## Start Frontend

打开另一个终端：

```bash
streamlit run frontend/main.py
```

默认访问：

```text
http://localhost:8501
```

本地运行时 Streamlit 默认连接：

```text
http://127.0.0.1:8000
```

也可以使用：

```bash
BACKEND_URL=http://127.0.0.1:8000 streamlit run frontend/main.py
```

---

# 🖥 Using the Web UI

进入：

```text
http://localhost:8501
```

在 **Issue Analysis** 页面填写：

```text
Repository Path
GitHub Repository
Issue Number
```

例如：

```text
Repository Path:
D:\projects\my-project

GitHub Repository:
owner/my-project

Issue Number:
42
```

GitHub Repository 同时支持：

```text
owner/repository
```

或者：

```text
https://github.com/owner/repository
```

点击：

```text
Analyze Issue
```

Agent 会首先读取 GitHub Issue，然后根据 Issue 内容自动检查本地 Repository。

---

# 🧠 Agent Execution Flow

核心 Agent 会维护一组消息：

```text
System Prompt
     │
User Request
     │
DeepSeek
     │
Tool Call?
 ┌───┴────┐
 │        │
Yes       No
 │        │
 ▼        ▼
Tool    Generate
 │      Final Report
 ▼
Tool Result
 │
 └──────────────► DeepSeek
```

每一个 Tool Call 都会产生一条 Agent Trace，例如：

```text
Step 1
Tool: read_issue

Step 2
Tool: list_files

Step 3
Tool: search_code

Step 4
Tool: read_file
```

当前 Agent 默认最多执行有限数量的工具调用步骤，以防止无限循环。

---

# 🔌 MCP

Repository MCP Server 使用 stdio transport。

正常通过 Web UI / FastAPI 执行分析时，**不需要手动启动 MCP Server**。

`MCPRepositoryClient` 会在分析开始时启动：

```bash
python run_mcp_server.py <repository_path>
```

对应的 MCP Server 子进程。

分析结束后连接会关闭。

同一次分析中的多个 Repository Tool Call 会复用同一个 MCP Server 连接。

---

## Run MCP Server Manually

如果需要单独调试 MCP：

```bash
python run_mcp_server.py /absolute/path/to/repository
```

例如：

```bash
python run_mcp_server.py ../my-project
```

MCP Server 会将该目录作为 Repository Root。

---

# 💾 Persistence

FastAPI 启动时会初始化数据库。

当前项目使用：

```text
SQLite
+
SQLAlchemy
```

分析结果可以保存，并在：

```text
Analysis History
```

页面重新加载。

注意：

Agent Execution Trace 当前主要用于本次分析展示，历史分析主要保存结构化 Analysis Report。

---

# ✅ Task Board

结构化分析报告中的 `Modification Plan` 可以自动转换成开发任务。

任务状态支持：

```text
todo
in_progress
done
```

一个 Analysis 默认只创建一组 Tasks。

如果已经生成过 Tasks，再次生成不会重复插入；删除原有 Tasks 后可以重新生成。

---

# 📝 Creating GitHub Issues from Tasks

Task 可以进一步生成 GitHub Issue。

流程为：

```text
Task
 │
 ▼
Generate Preview
 │
 ▼
Review Title / Body
 │
 ▼
Explicit User Confirmation
 │
 ▼
GitHub REST API
 │
 ▼
GitHub Issue
```

Preview 请求不会写入 GitHub。

只有执行最终创建操作时，才会调用 GitHub Issue Creation API。

因此建议始终：

```text
Preview → Review → Confirm → Create
```

---

# 🌐 API

## Health Check

```http
GET /health
```

---

## Run Issue Analysis

```http
POST /api/analyses/run
```

Request:

```json
{
  "repository_path": "/path/to/local/repository",
  "github_repository": "owner/repository",
  "issue_number": 42
}
```

---

## Save Analysis

```http
POST /api/analyses
```

---

## List Analysis History

```http
GET /api/analyses
```

---

## Get Analysis

```http
GET /api/analyses/{analysis_id}
```

---

## Generate Tasks

```http
POST /api/analyses/{analysis_id}/tasks
```

---

## List Tasks

```http
GET /api/tasks
```

Filter by analysis:

```http
GET /api/tasks?analysis_id=1
```

---

## Update Task Status

```http
PATCH /api/tasks/{task_id}
```

Example:

```json
{
  "status": "in_progress"
}
```

---

## Delete Task

```http
DELETE /api/tasks/{task_id}
```

---

## Delete Tasks by Analysis

```http
DELETE /api/tasks/by-analysis/{analysis_id}
```

---

## Preview GitHub Issue

```http
GET /api/tasks/{task_id}/github-issue/preview
```

此接口不会写入 GitHub。

---

## Create GitHub Issue

```http
POST /api/tasks/{task_id}/github-issue
```

需要配置：

```env
GITHUB_TOKEN=...
```

---

# 🐳 Docker

项目提供：

```text
Dockerfile
docker-compose.yml
```

Docker Compose 会启动两个 Service：

```text
backend
frontend
```

其中：

```text
backend  -> 8000
frontend -> 8501
```

---

## Configure Docker

`.env` 中除了 DeepSeek / GitHub 配置外，还需要提供待分析 Repository 的宿主机绝对路径：

```env
DEEPSEEK_API_KEY=your_deepseek_api_key
DEEPSEEK_MODEL=deepseek-v4-flash
GITHUB_TOKEN=your_github_token

HOST_REPOSITORY_PATH=/absolute/path/to/repository
```

然后：

```bash
docker compose up --build
```

访问：

```text
Frontend:
http://localhost:8501

Backend:
http://localhost:8000

Swagger:
http://localhost:8000/docs
```

Compose 会把：

```text
HOST_REPOSITORY_PATH
```

只读挂载到 Backend Container 的：

```text
/workspace/repository
```

因此使用 Docker Web UI 时，`Repository Path` 应填写：

```text
/workspace/repository
```

而不是宿主机路径。

---

# ⚠️ Docker + ripgrep

当前 Repository 的代码搜索功能使用：

```bash
rg
```

也就是 ripgrep。

现有 `Dockerfile` 主要安装 Python dependencies，并没有显式安装 `ripgrep`。

因此，如果 Agent 在 Docker Container 中调用：

```text
search_code
```

需要确保镜像中安装了 ripgrep。

可以在 Dockerfile 中加入类似：

```dockerfile
RUN apt-get update \
    && apt-get install -y --no-install-recommends ripgrep \
    && rm -rf /var/lib/apt/lists/*
```

然后重新构建：

```bash
docker compose build --no-cache
docker compose up
```

---

# 🧪 Testing

项目使用：

```text
pytest
```

运行测试：

```bash
pytest
```

显示详细输出：

```bash
pytest -v
```

运行单个测试：

```bash
pytest tests/test_xxx.py -v
```

---

# ⚠️ Current Development Notes

### `run_agent.py`

根目录中的 `run_agent.py` 保留了较早版本的 Agent 调用示例。

当前主流程已经演进为：

```text
FastAPI
    ↓
IssueAnalysisAgent
    ↓
MCPRepositoryClient
    ↓
stdio MCP Server
```

因此推荐通过：

```bash
uvicorn app.main:app
```

配合：

```bash
streamlit run frontend/main.py
```

运行完整应用，而不是将 `run_agent.py` 作为当前主要入口。

---

### Repository Path

传给 Agent 的路径必须是 **FastAPI Backend 所在环境实际能够访问的路径**。

本地运行时：

```text
/path/to/repository
```

Docker 运行时：

```text
/workspace/repository
```

---

### Large Files

Repository Reader 面向源码和文本文件。

超大文件、二进制文件或非 UTF-8 文件可能不会被读取，这可以避免大量无关内容被送入 Agent 上下文。

---

# 🔐 Security Model

项目在设计上将“分析”和“写操作”进行了分离。

### Local Repository

只读：

```text
List
Read
Search
Diff
```

不会直接修改源码。

### GitHub

Issue Analysis 主要是读取操作。

GitHub Issue Creation 属于写操作，并通过：

```text
Preview
↓
Explicit Confirmation
↓
Create
```

完成。

因此，请妥善保护：

```env
DEEPSEEK_API_KEY
GITHUB_TOKEN
```

不要将 `.env` 提交到 Git Repository。

---

# 💡 Example Use Cases

可以使用这个 Agent 分析类似问题：

```text
为什么登录接口偶尔返回 500？
```

```text
这个 Issue 可能涉及哪些文件？
```

```text
RepoService 是否存在目录穿越风险？
```

```text
为什么上传文件后数据库没有记录？
```

```text
这个 Bug 应该修改哪些模块？
```

```text
修复这个 Issue 需要补充哪些测试？
```

Agent 会根据 Issue 内容自主搜索 Repository，而不是要求用户手动把所有源码复制到 Prompt。

---

# 🛣 Possible Future Improvements

一些可以继续演进的方向：

* GitHub PR 自动生成
* Patch / Diff Proposal
* 自动生成单元测试
* Repository Embedding / Semantic Search
* 多 Repository 分析
* Issue Comment 自动同步
* GitHub Webhook Integration
* Background Task Queue
* Streaming Agent Trace
* Analysis Trace Persistence
* GitHub OAuth
* GitHub App Authentication
* More LLM Providers
* Agent Evaluation / Benchmark
* CI Integration

---

## License

当前 Repository 中未提供独立的开源 License 文件。

如果计划公开发布或允许其他开发者使用、修改和分发该项目，建议补充合适的 License，例如 MIT、Apache-2.0 等。

---

## Author

GitHub: [JENSINy](https://github.com/JENSINy)

Repository: [github-issue-agent](https://github.com/JENSINy/github-issue-agent)
