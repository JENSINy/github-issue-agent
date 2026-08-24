# GitHub Issue Analysis Agent

一个基于 **DeepSeek + MCP + FastAPI + Streamlit + SQLite** 构建的 GitHub Issue 智能分析 Agent。

它可以读取 GitHub Issue，并通过 MCP 工具分析本地代码仓库，自动定位相关文件、分析可能原因，并生成修改方案、测试计划和风险说明。

项目支持 Docker Compose 部署、分析历史、任务管理，以及 GitHub Issue Preview / Creation。

---

## Features

* GitHub Issue 自动读取与分析
* DeepSeek Tool Calling Agent
* MCP Repository 代码分析
* 文件浏览、代码搜索、Git Diff
* 结构化 Analysis Report
* Analysis History
* Task Board
* GitHub Issue Preview / Creation
* Docker Compose 部署
* SQLite 数据持久化

---

## Architecture

```text
Browser
  |
  v
Streamlit :8501
  |
  v
FastAPI :8000
  |
  v
IssueAnalysisAgent
  |
  +--> GitHub API
  |
  +--> DeepSeek API
  |
  v
MCPRepositoryClient
  |
  | stdio
  v
MCP Repository Server
  |
  v
/workspace/repository
```

MCP Server 不需要单独运行 Docker Container。

分析时 Backend 会自动启动 MCP Server 子进程。

---

## Tech Stack

| Component   | Technology             |
| ----------- | ---------------------- |
| Language    | Python 3.11            |
| LLM         | DeepSeek               |
| MCP         | Model Context Protocol |
| Backend     | FastAPI                |
| Frontend    | Streamlit              |
| Database    | SQLite + SQLAlchemy    |
| Git         | GitPython              |
| Code Search | ripgrep                |
| Container   | Docker Compose         |

---

## Project Structure

```text
github-issue-agent/
├── app/
│   ├── agent/
│   ├── api/
│   ├── database/
│   ├── mcp_client/
│   ├── mcp_server/
│   ├── services/
│   └── main.py
│
├── frontend/
├── data/
├── tests/
│
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── run_mcp_server.py
├── .env.example
└── README.md
```

---

# Repository Tools

Agent 可以通过 MCP 使用以下工具：

### `list_files`

查看仓库文件结构。

### `read_file`

读取 Repository 中的源码文件。

### `search_code`

使用 `ripgrep (rg)` 搜索代码。

### `get_git_diff`

读取当前 Git Diff。

Repository MCP 主要用于只读分析，不负责修改源码。

---

# Docker Deployment

## 1. Clone Repository

```bash
git clone https://github.com/JENSINy/github-issue-agent.git
cd github-issue-agent
```

---

## 2. Configure Environment

复制 `.env.example`：

Windows PowerShell：

```powershell
Copy-Item .env.example .env
```

Linux / macOS：

```bash
cp .env.example .env
```

修改 `.env`：

```env
DEEPSEEK_API_KEY=your_deepseek_api_key
DEEPSEEK_MODEL=deepseek-v4-flash

GITHUB_TOKEN=your_github_token

HOST_REPOSITORY_PATH=D:/project/agent/your-target-repository
```

`HOST_REPOSITORY_PATH` 是宿主机中需要分析的 Git Repository。

例如：

```env
HOST_REPOSITORY_PATH=D:/project/agent/ecommerce-support-agent
```

---

## 3. Build

```bash
docker compose build
```

该命令根据 Dockerfile 构建 Backend 和 Frontend 所需的 Docker Image。

Docker Image 中需要安装：

```text
git
ripgrep
```

因为：

```text
git      -> get_git_diff
ripgrep  -> search_code
```

---

## 4. Start

第一次建议：

```bash
docker compose up
```

该命令启动 Backend 和 Frontend，并直接显示日志。

启动成功后访问：

| Service  | URL                            |
| -------- | ------------------------------ |
| Frontend | `http://localhost:8501`        |
| Backend  | `http://localhost:8000`        |
| Health   | `http://localhost:8000/health` |
| Swagger  | `http://localhost:8000/docs`   |

---

## Repository Path

Docker 模式下需要特别注意 Repository Path。

假设 `.env`：

```env
HOST_REPOSITORY_PATH=D:/project/agent/ecommerce-support-agent
```

Docker 会挂载为：

```text
Host
D:/project/agent/ecommerce-support-agent

        ↓

Docker Backend
/workspace/repository
```

因此 Streamlit 页面中的：

```text
Repository Path
```

必须填写：

```text
/workspace/repository
```

不要填写 Windows 路径：

```text
D:/project/agent/ecommerce-support-agent
```

---

## 5. Run Analysis

访问：

```text
http://localhost:8501
```

填写：

```text
Repository Path:
/workspace/repository

GitHub Repository:
owner/repository

Issue Number:
issue number
```

然后点击：

```text
Analyze Issue
```

正常情况下 Agent 会：

```text
Read GitHub Issue
        ↓
Inspect Repository
        ↓
Search Related Code
        ↓
Read Source Files
        ↓
Analyze Cause
        ↓
Generate Analysis Report
```

---

# Analysis Report

分析结果主要包括：

```text
Issue Summary

Related Files

Possible Causes

Evidence

Modification Plan

Test Plan

Risks / Uncertainties
```

分析结果可以保存到：

```text
Analysis History
```

并进一步生成：

```text
Development Tasks
```

---

# Task Board

Modification Plan 可以转换为开发任务。

任务状态：

```text
todo
in_progress
done
```

典型流程：

```text
Analysis
   ↓
Generate Tasks
   ↓
Task Board
   ↓
GitHub Issue Preview
   ↓
Create GitHub Issue
```

---

# SQLite Persistence

Docker Compose 将：

```text
./data
```

挂载到：

```text
/app/data
```

数据库文件不会因为 Container 被重新创建而丢失。

---

# Common Docker Commands

查看 Container 状态：

```bash
docker compose ps
```

查看 Backend 日志：

```bash
docker compose logs -f backend
```

后台运行：

```bash
docker compose up -d
```

修改代码或 Dockerfile 后重新构建：

```bash
docker compose up -d --build
```

停止项目：

```bash
docker compose down
```

这些命令分别用于：

```text
docker compose ps
→ 查看运行状态

docker compose logs -f backend
→ 实时查看 Backend 日志

docker compose up -d
→ 后台启动

docker compose up -d --build
→ 重新构建并后台启动

docker compose down
→ 停止并删除 Container
```

---

# Troubleshooting

## MCP Connection Error

如果出现：

```text
Unable to connect to repository MCP server
```

首先检查页面中的 Repository Path 是否为：

```text
/workspace/repository
```

然后检查 Repository 是否成功挂载：

```bash
docker compose exec backend ls -la /workspace/repository
```

---

## Check Git

```bash
docker compose exec backend git --version
```

检查 Git 是否存在。

---

## Check ripgrep

```bash
docker compose exec backend rg --version
```

检查 `search_code` 依赖的 ripgrep 是否存在。

---

## Docker Hub Connection Error

如果构建时出现：

```text
failed to fetch oauth token
```

可以先测试：

```bash
docker pull python:3.11-slim
```

该命令用于单独测试 Docker Hub 是否能够正常拉取基础镜像。

---

# Local Development

不使用 Docker 时：

安装 Python Dependencies：

```bash
pip install -r requirements.txt
```

启动 Backend：

```bash
python -m uvicorn app.main:app --reload --port 8000
```

启动 Frontend：

```bash
streamlit run frontend/main.py
```

本地运行时 Repository Path 使用真实路径，例如：

```text
D:/project/agent/ecommerce-support-agent
```

Docker 模式则使用：

```text
/workspace/repository
```

---

# Testing

运行：

```bash
pytest
```

详细输出：

```bash
pytest -v
```

---

# Current Limitations

* Repository MCP 当前主要用于只读代码分析
* Docker Compose 一次挂载一个 Repository
* Code Search 依赖 ripgrep
* Git Diff 依赖 Git
* GitHub Issue Creation 需要 GitHub Token
* 当前使用 SQLite，更适合单实例运行

---

# Future Improvements

* GitHub PR Analysis
* Automatic Patch Generation
* Automatic Test Generation
* GitHub Webhook
* Multiple Repository Support
* Streaming Agent Trace
* Additional LLM Providers
* CI/CD Integration

---

# License

当前项目暂未提供独立开源 License。

---

# Author

GitHub: [JENSINy](https://github.com/JENSINy)

Repository: [github-issue-agent](https://github.com/JENSINy/github-issue-agent)
