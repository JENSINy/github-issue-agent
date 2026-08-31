# GitHub Issue Agent

一个基于 **DeepSeek + MCP + FastAPI + Streamlit + SQLite** 构建的 GitHub Issue 智能分析 Agent。

它可以读取 GitHub Issue，并通过 MCP Server 分析本地代码仓库，定位相关文件、分析可能原因，并生成结构化的修改方案和测试计划。

## 功能

- 读取 GitHub Issue
- 分析本地 Git 仓库
- DeepSeek Tool Calling
- MCP Repository Tools
- MCP Tool 动态发现
- Pydantic 结构化结果校验
- Analysis History
- Task Board
- GitHub Issue 创建
- Docker Compose 部署
- SQLite 数据持久化

## 架构

```text
Streamlit Frontend
        |
        v
FastAPI Backend
        |
        v
IssueAnalysisAgent
        |
        +-------------------+
        |                   |
        v                   v
   GitHub API          DeepSeek API
                            |
                            v
                  MCPRepositoryClient
                            |
                            v
                    MCP Server (stdio)
                            |
                            v
                    Local Repository
```

MCP Server 会由 Backend 自动通过 stdio 启动，不需要单独运行。

## Repository Tools

当前 MCP Server 提供：

- `list_files`
- `read_file`
- `search_code`
- `get_git_diff`

Repository Tool 通过 MCP SDK 动态发现。

Agent 不再重复维护 Repository Tool 的静态 JSON Schema 和固定映射。

如果以后新增：

```python
@mcp.tool()
def get_commit_history(...):
    ...
```

Agent 可以自动发现并调用，不需要再同步修改多个文件。

## 技术栈

- Python 3.11
- FastAPI
- Streamlit
- DeepSeek API
- OpenAI Python SDK
- Model Context Protocol (MCP)
- Pydantic
- pydantic-settings
- SQLAlchemy
- SQLite
- httpx
- Docker Compose
- pytest
- pytest-asyncio

## 项目结构

```text
github-issue-agent/
├── app/
│   ├── agent/
│   │   ├── issue_agent.py
│   │   ├── prompts.py
│   │   ├── tool_definitions.py
│   │   └── tool_executor.py
│   ├── core/
│   │   ├── config.py
│   │   └── container.py
│   ├── mcp_client/
│   │   └── repo_client.py
│   ├── mcp_server/
│   │   └── server.py
│   ├── models/
│   ├── services/
│   ├── tools/
│   └── main.py
├── frontend/
├── tests/
├── data/
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── run_mcp_server.py
└── README.md
```

## 环境配置

在项目根目录创建 `.env`：

```env
DEEPSEEK_API_KEY=your_deepseek_api_key
DEEPSEEK_MODEL=deepseek-v4-flash
DEEPSEEK_BASE_URL=https://api.deepseek.com

GITHUB_TOKEN=your_github_token
GITHUB_API_BASE_URL=https://api.github.com

HOST_REPOSITORY_PATH=D:/path/to/your/repository
```

如果分析 Private Repository，需要确保 `GITHUB_TOKEN` 有目标仓库和 Issue 的读取权限。

## Docker 运行

推荐使用 Docker Compose。

首次启动：

```bash
docker compose up --build
```

后台运行：

```bash
docker compose up -d --build
```

停止：

```bash
docker compose down
```

启动后访问：

- Frontend：`http://localhost:8501`
- Backend：`http://localhost:8000`
- Health：`http://localhost:8000/health`
- Swagger：`http://localhost:8000/docs`

## Docker Repository Path

`.env` 中配置宿主机仓库：

```env
HOST_REPOSITORY_PATH=D:/path/to/your/repository
```

Docker 会将它挂载到 Backend：

```text
/workspace/repository
```

因此 Streamlit 页面中的：

```text
Repository Path
```

填写：

```text
/workspace/repository
```

GitHub Repository 填写：

```text
owner/repository
```

例如：

```text
JENSINy/github-issue-agent
```

不要填写完整 GitHub URL。

## 本地运行

安装依赖：

```bash
pip install -r requirements.txt
```

启动 Backend：

```bash
python -m uvicorn app.main:app --reload --port 8000
```

另开终端启动 Frontend：

```bash
streamlit run frontend/main.py
```

本地运行时，Repository Path 使用本机真实路径。

例如：

```text
D:/project/agent/example-repository
```

## MCP Tool 动态发现

Repository Tools 只需要在 MCP Server 中定义：

```python
@mcp.tool()
def search_code(
    keyword: str,
    max_results: int = 50,
):
    ...
```

Agent 会通过：

```text
list_tools()
```

动态获取 Tool 的：

- 名称
- 描述
- 参数 Schema

然后通过：

```text
call_tool(name, arguments)
```

统一执行。

这样可以避免在：

```text
tool_definitions.py
tool_executor.py
repo_client.py
```

中重复维护 Repository Tool 信息。

`read_issue` 属于应用本地 Tool，不属于 Repository MCP Tool。

## 结构化分析结果

最终分析结果使用 Pydantic `AnalysisReport` 校验。

主要包含：

- Issue Summary
- Related Files
- Possible Causes
- Evidence
- Modification Plan
- Test Plan
- Risks

DeepSeek 最终返回 JSON，并通过：

```python
AnalysisReport.model_validate_json(content)
```

直接解析和校验。

如果 DeepSeek 偶发返回空内容，最终报告阶段会进行有限次数重试。

## 测试

运行全部测试：

```bash
pytest -v
```

运行 MCP 集成测试：

```bash
pytest tests/test_mcp_integration.py -v
```

运行 Agent 测试：

```bash
pytest tests/test_issue_agent.py -v
```

测试主要覆盖：

- Agent 执行流程
- MCP Tool 动态发现
- MCP Tool 动态调用
- MCP Integration
- GitHub Service
- Repository Service
- Tool 参数校验
- API
- Analysis Service
- Task Service

## 常见问题

### GitHub Repository 或 Issue 找不到

如果出现：

```text
GitHub repository or Issue was not found.
Check repository name and token access.
```

检查：

- Repository 是否填写为 `owner/repository`
- Issue Number 是否存在
- `GITHUB_TOKEN` 是否配置
- Token 是否有 Private Repository 权限

查看 Docker 中的 GitHub 环境变量：

```powershell
docker compose exec backend env | Select-String GITHUB
```

### MCP Repository 错误

Docker 模式下 Repository Path 应该填写：

```text
/workspace/repository
```

检查 Repository 是否正确挂载：

```bash
docker compose exec backend ls -la /workspace/repository
```

### Backend 是否正常

检查：

```text
http://localhost:8000/health
```

或：

```bash
docker compose ps
```

查看 Backend 日志：

```bash
docker compose logs -f backend
```

### 浏览器无法访问 0.0.0.0

如果日志显示：

```text
Uvicorn running on http://0.0.0.0:8000
```

浏览器应该访问：

```text
http://localhost:8000
```

而不是：

```text
http://0.0.0.0:8000
```

## 安全说明

Repository MCP Tools 按只读分析设计。

Docker 中目标 Repository 推荐以只读方式挂载，Repository Tools 不提供文件写入能力。

GitHub 写操作需要单独的应用操作和具有对应权限的 GitHub Token。

## License

当前项目暂未指定 License。
