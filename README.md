# 知识问答系统 - Agentic RAG

一个基于 Agentic RAG 的知识问答系统，采用 [Agent Skills 规范](https://agentskills.io) 实现可扩展的技能插件系统。

## 项目结构

```
AgentWithSkills/
├── frontend/                    # React 前端项目
│   ├── src/
│   │   ├── components/          # React 组件
│   │   ├── hooks/               # 自定义 Hooks
│   │   ├── services/            # API 服务
│   │   └── index.css            # 样式文件
│   ├── package.json
│   └── vite.config.js
│
├── backend/                     # FastAPI 后端项目
│   ├── app/
│   │   ├── agent/               # AI Agent 核心
│   │   │   ├── core.py          # Agent 主逻辑
│   │   │   ├── memory.py        # 对话记忆
│   │   │   └── skill_loader.py  # Skill 加载器
│   │   ├── rag/                 # RAG 检索模块
│   │   │   ├── embeddings.py    # 文本嵌入
│   │   │   ├── vectorstore.py   # ChromaDB 封装
│   │   │   └── document_loader.py
│   │   ├── routers/             # API 路由
│   │   ├── models/              # 数据模型
│   │   ├── config.py            # 配置管理
│   │   └── main.py              # 应用入口
│   ├── skills/                  # Skills 目录（Agent Skills 规范）
│   │   ├── calculator/
│   │   │   └── SKILL.md
│   │   ├── knowledge-search/
│   │   │   └── SKILL.md
│   │   └── web-search/
│   │       └── SKILL.md
│   ├── knowledge_base/          # 知识库文档目录
│   ├── requirements.txt
│   └── .env.example
│
└── README.md
```

## 核心特性

- **Agentic RAG**: 智能意图分析，自动选择合适的技能进行回答
- **Agent Skills 规范**: 采用开放的 Skill 格式标准，一次编写，到处可用
- **渐进式披露**: 启动时只加载元数据，激活时才加载完整指令，节省上下文
- **流式响应**: 支持流式输出，实时展示回答
- **知识库管理**: 支持 PDF、TXT、MD 格式文档上传
- **对话历史**: 本地持久化的对话记录管理

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | React 18 + Vite |
| 后端 | FastAPI (Python 3.10+) |
| AI 模型 | 硅基流动 GLM-4 |
| 向量数据库 | ChromaDB |
| 文本嵌入 | BGE-Large-ZH |
| Skill 规范 | [Agent Skills](https://agentskills.io) |

---

## Agent Skills 工作原理

本项目采用 [Agent Skills 规范](https://agentskills.io/specification) 实现技能扩展系统。这是一个开放的格式标准，让 Agent 能够发现、激活和使用各种专业技能。

### 什么是 Skill？

Skill 是一个包含指令、脚本和资源的目录，Agent 可以发现并使用它来更好地完成特定任务。核心思想是：**一次编写，到处可用**。

### Skill 目录结构

```
skills/
├── calculator/              # 数学计算技能
│   └── SKILL.md            # 必需：元数据 + 指令
├── knowledge-search/        # 知识库检索技能
│   └── SKILL.md
└── web-search/             # 联网搜索技能
    ├── SKILL.md
    ├── scripts/            # 可选：可执行脚本
    ├── references/         # 可选：详细参考文档
    └── assets/             # 可选：模板、资源文件
```

### SKILL.md 格式

每个 Skill 必须包含一个 `SKILL.md` 文件，格式如下：

```markdown
---
name: skill-name
description: 技能描述，告诉 Agent 何时使用此技能
license: Apache-2.0
metadata:
  author: your-name
  version: "1.0"
compatibility: 环境要求（可选）
---

# 技能指令

这里是 Agent 激活技能后需要遵循的具体指令...
```

**Frontmatter 字段说明：**

| 字段 | 必需 | 说明 |
|------|------|------|
| `name` | ✓ | 技能名称，1-64字符，小写字母、数字、连字符 |
| `description` | ✓ | 技能描述，说明功能和使用场景，最多1024字符 |
| `license` | | 许可证信息 |
| `compatibility` | | 环境依赖说明 |
| `metadata` | | 自定义元数据 |
| `allowed-tools` | | 预批准的工具列表（实验性） |

### 渐进式披露机制

这是 Agent Skills 规范的核心设计，用于高效使用上下文：

```
┌─────────────────────────────────────────────────────────────┐
│  阶段 1: 元数据加载（~100 tokens）                           │
│  ─────────────────────────────────────────────────────────  │
│  启动时加载所有 skill 的 name + description                  │
│  用于判断哪些 skill 可能与用户问题相关                        │
│                                                             │
│  <available_skills>                                         │
│    <skill>                                                  │
│      <name>calculator</name>                                │
│      <description>执行数学计算...</description>              │
│      <location>/path/to/SKILL.md</location>                 │
│    </skill>                                                 │
│  </available_skills>                                        │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  阶段 2: 完整指令加载（建议 <5000 tokens）                    │
│  ─────────────────────────────────────────────────────────  │
│  当 Agent 决定激活某技能时，加载完整 SKILL.md 内容           │
│  包含具体的执行步骤、示例、注意事项等                         │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  阶段 3: 资源按需加载                                        │
│  ─────────────────────────────────────────────────────────  │
│  根据需要加载 scripts/、references/、assets/ 中的文件        │
│  只在使用时才加载，避免占用上下文                             │
└─────────────────────────────────────────────────────────────┘
```

### Skill 加载流程

```python
# 1. 启动时发现所有 Skills
loader = SkillLoader('skills')
properties = loader.discover()  # 只读取 name 和 description

# 2. 生成 Agent 可用的技能列表
skills_prompt = loader.to_prompt()
# 输出:
# <available_skills>
#   <skill>
#     <name>calculator</name>
#     <description>...</description>
#     <location>...</location>
#   </skill>
# </available_skills>

# 3. 当 Agent 决定使用某技能时，加载完整内容
skill = loader.get_skill('calculator')
print(skill.body)  # Markdown 指令内容
```

---

## 模型与 Agent 的交互流程

这是理解 Agent Skills 的核心部分：**模型如何激活技能，Agent 如何执行**。

### 总体架构

```
┌─────────────┐      ┌─────────────┐      ┌─────────────┐
│    用户     │ ──→ │    Agent    │ ──→ │    模型     │
│  (前端)     │ ←── │  (后端)     │ ←── │   (LLM)     │
└─────────────┘      └─────────────┘      └─────────────┘
                            │
                            ↓
                     ┌─────────────┐
                     │   Skills    │
                     │  (插件系统)  │
                     └─────────────┘
```

### 交互时序图

```
用户           Agent              模型            Skill
 │              │                  │               │
 │  发送问题    │                  │               │
 │─────────────→│                  │               │
 │              │  System Prompt   │               │
 │              │  + <available_skills>            │
 │              │─────────────────→│               │
 │              │                  │               │
 │              │                  │ 分析问题      │
 │              │                  │ 决定调用skill │
 │              │                  │               │
 │              │  Tool Call:      │               │
 │              │  activate_skill  │               │
 │              │←─────────────────│               │
 │              │                  │               │
 │              │  执行 skill      │               │
 │              │──────────────────────────────────→│
 │              │                  │               │
 │              │  Skill 结果      │               │
 │              │←──────────────────────────────────│
 │              │                  │               │
 │              │  Tool Result:    │               │
 │              │  "从知识库找到..."│               │
 │              │─────────────────→│               │
 │              │                  │               │
 │              │  最终回答        │               │
 │              │←─────────────────│               │
 │              │                  │               │
 │  流式响应    │                  │               │
 │←─────────────│                  │               │
```

### 技能激活机制

本系统使用 **Tool Calling（函数调用）** 机制激活技能：

#### 1. Agent 注册工具给模型

```python
tools = [
    {
        "type": "function",
        "function": {
            "name": "activate_skill",
            "description": "激活一个技能来处理特定任务",
            "parameters": {
                "type": "object",
                "properties": {
                    "skill_name": {
                        "type": "string",
                        "description": "要激活的技能名称"
                    },
                    "query": {
                        "type": "string",
                        "description": "传给技能的具体查询"
                    }
                },
                "required": ["skill_name"]
            }
        }
    }
]
```

#### 2. 模型决定调用工具

当模型判断需要使用某技能时，返回工具调用请求：

```json
{
    "tool_calls": [
        {
            "function": {
                "name": "activate_skill",
                "arguments": "{\"skill_name\": \"knowledge-search\", \"query\": \"什么是机器学习\"}"
            }
        }
    ]
}
```

#### 3. Agent 执行技能

```python
async def _execute_skill(self, skill_name: str, query: str):
    # 1. 加载完整 skill 内容
    skill = self._get_or_load_skill(skill_name)
    
    # 2. 执行 skill 特定的逻辑
    executor = self._skill_executors.get(skill_name)
    result = await executor(query)
    
    # 3. 返回结果给模型
    return {"success": True, "result": result}
```

#### 4. 多轮 Agentic 循环

```python
async def chat(self, message: str):
    for iteration in range(max_iterations):
        # 发送消息给模型（包含所有可用工具）
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            tools=self._get_tools_definition(),
            tool_choice="auto",
        )
        
        # 检查模型是否请求调用工具
        if response.choices[0].message.tool_calls:
            # 执行工具（激活技能）
            result = await self._execute_skill(...)
            # 将结果发回模型继续处理
            messages.append({"role": "tool", "content": result})
            continue
        
        # 没有工具调用，返回最终答案
        return response.content
```

### 具体示例

**用户问题**: "什么是深度学习？请从知识库中查找"

**交互过程**:

```
[第1轮]
→ Agent 发送给模型:
  System: "你是助手...可用技能: <available_skills>...</available_skills>"
  User: "什么是深度学习？请从知识库中查找"

← 模型返回:
  Tool Call: activate_skill(skill_name="knowledge-search", query="什么是深度学习")

← Agent 执行:
  向量搜索知识库 → 返回相关文档片段

[第2轮]
→ Agent 发送给模型:
  Tool Result: "从知识库中找到以下相关信息: [文档1] 深度学习是... [文档2] ..."

← 模型返回:
  最终回答: "根据知识库信息，深度学习是..."

→ Agent 流式返回给用户
```

### Skill Executor 注册

每个 Skill 可以注册一个执行器（Python 异步函数）：

```python
# 注册执行器
self._skill_executors = {
    "knowledge-search": self._execute_knowledge_search,
    "calculator": self._execute_calculator,
    "web-search": self._execute_web_search,
}

# 自定义执行器
async def _execute_knowledge_search(self, query: str) -> str:
    results = await self.vector_store.search(query)
    return format_results(results)
```

---

## 开发自定义 Skill

### Agent 如何使用 Skills

```
用户问题: "计算 123 * 456"
        │
        ▼
┌─────────────────────────┐
│ Agent 分析意图           │
│ 匹配 description 中的关键词│
└─────────────────────────┘
        │
        ▼
┌─────────────────────────┐
│ 激活 calculator 技能     │
│ 加载完整 SKILL.md 内容   │
└─────────────────────────┘
        │
        ▼
┌─────────────────────────┐
│ 按技能指令执行计算        │
│ 返回结果给用户           │
└─────────────────────────┘
```

---

## 快速开始

### 1. 环境要求

- Python 3.10+
- Node.js 18+

### 2. 后端配置

```bash
cd backend

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或 venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 复制并配置环境变量
cp .env.example .env
# 编辑 .env 文件，填入你的 API Key
```

`.env` 文件配置：
```env
SILICON_FLOW_API_KEY=your_api_key_here
SILICON_FLOW_BASE_URL=https://api.siliconflow.cn/v1
CHAT_MODEL=THUDM/glm-4-9b-chat
EMBEDDING_MODEL=BAAI/bge-large-zh-v1.5
```

### 3. 启动后端

```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

访问 http://localhost:8000/docs 查看 API 文档。

### 4. 启动前端

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

访问 http://localhost:5173 使用应用。

---

## API 接口

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | /api/chat | 发送消息（支持流式） |
| GET | /api/conversations | 获取对话列表 |
| GET | /api/conversations/{id} | 获取对话详情 |
| DELETE | /api/conversations/{id} | 删除对话 |
| POST | /api/knowledge/upload | 上传文档 |
| GET | /api/skills | 获取技能列表 |
| GET | /api/knowledge/stats | 获取知识库统计 |

---

## 开发自定义 Skill

### 创建新 Skill

1. 在 `backend/skills/` 下创建目录：

```bash
mkdir -p backend/skills/my-skill
```

2. 创建 `SKILL.md` 文件：

```markdown
---
name: my-skill
description: 我的自定义技能。当用户问关于X的问题时使用此技能。
license: MIT
metadata:
  author: your-name
  version: "1.0"
---

# 技能指令

## 何时使用
当用户问关于 [特定场景] 的问题时激活此技能。

## 如何执行
1. 步骤一
2. 步骤二
3. 返回结果

## 示例
输入: "..."
输出: "..."
```

### Skill 名称规范

- 1-64 个字符
- 只能包含小写字母 (a-z)、数字 (0-9) 和连字符 (-)
- 不能以连字符开头或结尾
- 不能包含连续的连字符
- **必须与目录名相同**

```
✓ calculator
✓ web-search
✓ knowledge-search
✗ My-Skill        (大写不允许)
✗ -calculator     (不能以连字符开头)
✗ web--search     (不能有连续连字符)
```

### 添加脚本支持

```
skills/
└── data-analysis/
    ├── SKILL.md
    ├── scripts/
    │   └── analyze.py      # 可执行脚本
    └── references/
        └── api-docs.md     # 详细参考文档
```

在 `SKILL.md` 中引用：

```markdown
执行数据分析时，运行：

```bash
python scripts/analyze.py --input <data_file>
```

如需 API 详细信息，参考 [API 文档](references/api-docs.md)。
```

---

## 内置 Skills

| Skill | 描述 |
|-------|------|
| calculator | 执行数学计算，支持加减乘除、幂运算、开方等 |
| knowledge-search | 从知识库中检索相关文档和信息 |
| web-search | 联网搜索信息，获取实时新闻、数据（模拟） |

---

## 参考资料

- [Agent Skills 官方文档](https://agentskills.io)
- [Agent Skills 规范](https://agentskills.io/specification)
- [示例 Skills 仓库](https://github.com/anthropics/skills)

---

## 许可证

MIT License
