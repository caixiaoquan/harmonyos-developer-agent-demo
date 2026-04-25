"""Core AI Agent implementation with Agentic RAG.

This agent uses the Agent Skills specification for skill management.
Reference: https://agentskills.io/specification

## Tool-based Architecture

The model has access to internal tools:
1. search_knowledge - Search the knowledge base
2. search_web - Search the web using Huawei API
3. search_web_aliyun - Search the web using Aliyun API

Skills provide high-level instructions for the model.
"""

import json
import re
import logging
from typing import Dict, Any, Optional, AsyncGenerator, List
import httpx
from openai import AsyncOpenAI
from app.config import get_settings
from app.rag import get_vector_store
from app.agent.skill_loader import get_skill_loader, Skill
from app.agent.memory import get_memory_manager
from app.huawei_web_search import get_huawei_search_service
from app.aliyun_web_search import get_aliyun_search_service

logger = logging.getLogger(__name__)


class AIAgent:
    """AI Agent with Progressive Skill Disclosure.

    ## Architecture

    1. **Skills** - Progressive disclosure (Tier 1: list, Tier 2: details)
    2. **Tools** - Internal capabilities (search_knowledge, search_web, activate_skill)
    3. **Memory** - Conversation history management

    ## Progressive Disclosure Flow

    1. System prompt lists available skills with descriptions (Tier 1)
    2. Model decides which skill to use based on user intent
    3. Model calls activate_skill to get detailed instructions (Tier 2)
    4. Model uses skill instructions to process user request
    """

    def __init__(self, skills_dir: str = "skills"):
        settings = get_settings()
        http_client = httpx.AsyncClient(
            timeout=httpx.Timeout(120.0, connect=60.0),
        )
        self.client = AsyncOpenAI(
            api_key=settings.silicon_flow_api_key,
            base_url=settings.silicon_flow_base_url,
            timeout=120.0,
            max_retries=2,
            http_client=http_client,
        )
        self.model = settings.chat_model
        self.vector_store = get_vector_store()
        self.memory_manager = get_memory_manager()

        self.skill_loader = get_skill_loader(skills_dir)
        self._skill_properties = self.skill_loader.discover()
        self._loaded_skills: Dict[str, Skill] = {}
        self._active_skills: Dict[str, str] = {}

    def get_system_prompt(self, active_skills: List[str] = None) -> str:
        """Generate the system prompt with progressive skill disclosure.

        Tier 1: List all available skills with descriptions
        Tier 2: Include detailed skill body for active skills
        """
        base_prompt = """你是一个智能助手，具备多种专业技能。

## 重要规则（必须严格遵守）

- **思考过程必须使用中文**：你的所有推理、分析和思考过程（包括深度思考）都必须使用中文进行，绝对不允许使用英文思考
- **回复使用中文**：与用户的交流使用中文
- **内部推理语言**：在进行工具调用决策、信息检索评估、答案组织等所有内部思考活动时，必须全程使用中文

## 可用技能

根据用户需求，选择合适的技能来处理请求。以下是可用的技能列表：

"""
        for props in self._skill_properties:
            base_prompt += f"- **{props.name}**: {props.description}\n"

        base_prompt += """
## 技能使用方式

当用户的问题需要特定技能时：
1. 调用 `activate_skill` 工具激活相应技能
2. 获取技能的详细指令后，按照指令处理用户请求

如果用户的问题可以直接回答，无需激活技能。
"""
        if active_skills:
            base_prompt += "\n## 当前激活的技能\n\n"
            for skill_name in active_skills:
                skill = self._get_or_load_skill(skill_name)
                if skill:
                    base_prompt += f"### {skill_name}\n\n{skill.body}\n\n"
                    resource_summary = skill.get_resource_summary()
                    if resource_summary:
                        base_prompt += resource_summary + "\n"

        return base_prompt

    def _get_or_load_skill(self, skill_name: str) -> Optional[Skill]:
        """Get a skill, loading it if not cached."""
        if skill_name in self._loaded_skills:
            return self._loaded_skills[skill_name]

        skill = self.skill_loader.get_skill(skill_name)
        if skill:
            self._loaded_skills[skill_name] = skill
        return skill

    def _get_tools_definition(self, active_skills: List[str] = None) -> List[Dict]:
        """Define tools available to the model.
        
        Tools are dynamically provided based on active skills:
        - Initially, only activate_skill is available
        - After activating a skill, skill-specific tools become available
        """
        if active_skills is None:
            active_skills = []
            
        skill_names = [props.name for props in self._skill_properties]
        skill_enum = {"type": "string", "enum": skill_names, "description": "要激活的技能名称"}

        tools = [
            {
                "type": "function",
                "function": {
                    "name": "activate_skill",
                    "description": f"激活一个技能以获取详细的处理指令。可用的技能: {', '.join(skill_names)}。当用户的问题需要特定专业技能时调用此工具。",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "skill_name": skill_enum,
                        },
                        "required": ["skill_name"],
                    },
                },
            },
        ]
        
        if "agentic-rag" in active_skills or "harmonyos-debug" in active_skills:
            tools.extend([
                {
                    "type": "function",
                    "function": {
                        "name": "search_knowledge",
                        "description": "从知识库中检索相关信息。适用于查询已上传文档中的内容、专业知识库等。",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "query": {
                                    "type": "string",
                                    "description": "检索关键词或问题",
                                },
                                "n_results": {
                                    "type": "integer",
                                    "description": "返回结果数量，默认3",
                                    "default": 3,
                                },
                            },
                            "required": ["query"],
                        },
                    },
                },
                {
                    "type": "function",
                    "function": {
                        "name": "search_web",
                        "description": "联网搜索获取最新信息（华为API）。适用于查询新闻、实时数据、最新动态、技术文档等互联网公开信息。",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "query": {
                                    "type": "string",
                                    "description": "搜索关键词",
                                },
                            },
                            "required": ["query"],
                        },
                    },
                },
                {
                    "type": "function",
                    "function": {
                        "name": "search_web_aliyun",
                        "description": "联网搜索获取最新信息（阿里云API）。适用于查询新闻、实时数据、最新动态、技术文档等互联网公开信息。支持多轮对话上下文。",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "query": {
                                    "type": "string",
                                    "description": "搜索关键词",
                                },
                                "top_k": {
                                    "type": "integer",
                                    "description": "返回结果数量，默认5",
                                    "default": 5,
                                },
                            },
                            "required": ["query"],
                        },
                    },
                },
            ])

        return tools

    async def _execute_search_knowledge(self, query: str, n_results: int = 3) -> str:
        """Execute knowledge base search."""
        if self.vector_store.count() == 0:
            return "知识库为空，请先上传文档。"

        results = await self.vector_store.search(query, n_results=n_results)

        if not results["documents"]:
            return "未在知识库中找到相关信息。"

        output_parts = ["从知识库中找到以下相关信息:\n"]
        for i, (doc, meta) in enumerate(zip(results["documents"], results["metadatas"])):
            source = meta.get("source", "unknown") if meta else "unknown"
            output_parts.append(f"[文档{i+1}] (来源: {source})")
            output_parts.append(f"{doc[:500]}..." if len(doc) > 500 else doc)
            output_parts.append("")

        return "\n".join(output_parts)

    async def _execute_search_web(self, query: str) -> str:
        """Execute web search using Huawei AI Networking API."""
        clean_query = query
        for kw in ["搜索", "查找", "搜索一下", "帮我找", "一下"]:
            clean_query = clean_query.replace(kw, "")
        clean_query = clean_query.strip()

        settings = get_settings()

        if not settings.huawei_web_search_enabled:
            return f"""[模拟搜索结果]
搜索关键词: {clean_query}

注意: 华为联网搜索服务未启用。
请在 .env 中配置:
- HUAWEI_WEB_SEARCH_ENABLED=true
- HUAWEI_CREDENTIALS_PATH=/path/to/credentials.json"""

        try:
            search_service = get_huawei_search_service()
            results = await search_service.search(clean_query)
            return search_service.format_results(results, clean_query)
        except FileNotFoundError as e:
            return f"[搜索错误] 凭证文件未找到: {str(e)}\n请检查 HUAWEI_CREDENTIALS_PATH 配置"
        except ValueError as e:
            return f"[搜索错误] 配置错误: {str(e)}"
        except RuntimeError as e:
            return f"[搜索错误] {str(e)}"
        except Exception as e:
            return f"[搜索错误] 未知错误: {str(e)}"

    async def _execute_search_web_aliyun(self, query: str, top_k: int = 5) -> str:
        """Execute web search using Aliyun OpenSearch API."""
        clean_query = query
        for kw in ["搜索", "查找", "搜索一下", "帮我找", "一下"]:
            clean_query = clean_query.replace(kw, "")
        clean_query = clean_query.strip()

        settings = get_settings()

        if not settings.aliyun_web_search_enabled:
            return f"""[模拟搜索结果]
搜索关键词: {clean_query}

注意: 阿里云联网搜索服务未启用。
请在 .env 中配置:
- ALIYUN_WEB_SEARCH_ENABLED=true
- ALIYUN_WEB_SEARCH_API_KEY=your-api-key
- ALIYUN_WEB_SEARCH_HOST=https://opensearch.aliyuncs.com"""

        try:
            search_service = get_aliyun_search_service()
            if not search_service:
                return f"[搜索错误] 阿里云搜索服务未正确配置"

            results = await search_service.search(
                query=clean_query,
                top_k=top_k,
            )
            return search_service.format_results(results, clean_query)
        except RuntimeError as e:
            return f"[搜索错误] {str(e)}"
        except Exception as e:
            return f"[搜索错误] 未知错误: {str(e)}"

    async def _execute_tool(self, tool_name: str, arguments: Dict, active_skills: List[str] = None) -> tuple:
        """Execute a tool and return results.

        Returns:
            tuple: (result_string, updated_active_skills)
        """
        if active_skills is None:
            active_skills = []

        if tool_name == "activate_skill":
            skill_name = arguments.get("skill_name", "")
            skill_names = [props.name for props in self._skill_properties]
            if skill_name not in skill_names:
                return f"错误: 未知的技能 '{skill_name}'。可用技能: {', '.join(skill_names)}", active_skills

            skill = self._get_or_load_skill(skill_name)
            if not skill:
                return f"错误: 无法加载技能 '{skill_name}'", active_skills

            new_active_skills = list(set(active_skills + [skill_name]))

            result = f"""技能 '{skill_name}' 已激活。

## 技能指令

{skill.body}
"""
            references_content = skill.get_references_content()
            if references_content:
                result += f"\n{references_content}"

            resource_summary = skill.get_resource_summary()
            if resource_summary:
                result += f"\n{resource_summary}"

            return result, new_active_skills

        elif tool_name == "search_knowledge":
            return await self._execute_search_knowledge(
                arguments.get("query", ""),
                arguments.get("n_results", 3)
            ), active_skills

        elif tool_name == "search_web":
            return await self._execute_search_web(arguments.get("query", "")), active_skills

        elif tool_name == "search_web_aliyun":
            return await self._execute_search_web_aliyun(
                arguments.get("query", ""),
                arguments.get("top_k", 5)
            ), active_skills

        else:
            return f"Unknown tool: {tool_name}", active_skills

    async def chat(
        self,
        message: str,
        conversation_id: Optional[str] = None,
    ) -> AsyncGenerator[str, None]:
        """Process a message with tool calling support.

        This implements the Agentic loop with Progressive Skill Disclosure:
        1. Send user message with skill list (Tier 1)
        2. If model activates a skill, provide detailed instructions (Tier 2)
        3. If model calls tools, execute them
        4. Send tool results back to model
        5. Repeat until model produces final response
        """
        if not conversation_id:
            conversation_id = self.memory_manager.create_conversation()

        self.memory_manager.add_message(conversation_id, "user", message)

        tool_events: List[Dict[str, Any]] = []
        temp_context: List[Dict[str, str]] = []
        active_skills: List[str] = []
        max_iterations = 10
        reasoning_rounds: List[Dict[str, Any]] = []

        for iteration in range(max_iterations):
            messages = await self._build_messages(conversation_id, temp_context, active_skills)

            current_tools = [t["function"]["name"] for t in self._get_tools_definition(active_skills)]
            tool_check_request = {
                "model": self.model,
                "messages": messages,
                "tools": current_tools,
                "active_skills": active_skills,
                "iteration": iteration + 1,
            }
            logger.info("=" * 80)
            logger.info("[MODEL CALL - TOOL CHECK] Iteration %d", iteration + 1)
            logger.info("[MODEL CALL - TOOL CHECK] Request body:\n%s", json.dumps(tool_check_request, ensure_ascii=False, indent=2))

            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=self._get_tools_definition(active_skills),
                tool_choice="auto",
                temperature=0.7,
                max_tokens=2000,
                extra_body={"thinking": {"type": "enabled", "budget_tokens": 4096}},
            )

            assistant_message = response.choices[0].message
            
            logger.debug("Response message attributes: %s", dir(assistant_message))
            logger.debug("Response message dict: %s", assistant_message.model_dump() if hasattr(assistant_message, 'model_dump') else str(assistant_message))
            
            reasoning_content_this_round = getattr(assistant_message, 'reasoning_content', None) or ''
            if not reasoning_content_this_round:
                raw_reasoning = getattr(response, 'reasoning_content', None)
                if raw_reasoning:
                    reasoning_content_this_round = raw_reasoning
            
            logger.info("Reasoning content this round (iteration %d): %s", iteration + 1, 
                       reasoning_content_this_round[:200] if reasoning_content_this_round else "EMPTY")
            
            reasoning_rounds.append({
                "round": iteration + 1,
                "phase": "tool_check",
                "content": reasoning_content_this_round
            })
            
            if reasoning_content_this_round:
                yield f"data: {json.dumps({'reasoning': reasoning_content_this_round, 'round': iteration + 1, 'phase': 'tool_check'}, ensure_ascii=False)}\n\n"

            tool_check_response = {
                "model": self.model,
                "has_tool_calls": bool(assistant_message.tool_calls),
                "content": assistant_message.content,
                "reasoning_content": reasoning_content_this_round,
                "reasoning_rounds_count": len(reasoning_rounds),
                "tool_calls": [
                    {
                        "function": tc.function.name,
                        "arguments": tc.function.arguments
                    } for tc in (assistant_message.tool_calls or [])
                ] if assistant_message.tool_calls else [],
            }
            logger.info("[MODEL CALL - TOOL CHECK] Response body:\n%s", json.dumps(tool_check_response, ensure_ascii=False, indent=2))
            logger.info("=" * 80)

            if assistant_message.tool_calls:
                for tool_call in assistant_message.tool_calls:
                    tool_name = tool_call.function.name
                    try:
                        args = json.loads(tool_call.function.arguments)
                    except json.JSONDecodeError:
                        args = {}

                    tool_call_request = {
                        "tool": tool_name,
                        "arguments": args,
                    }
                    logger.info("-" * 40)
                    logger.info("[TOOL CALL] Request:\n%s", json.dumps(tool_call_request, ensure_ascii=False, indent=2))

                    tool_event = {
                        "type": "tool_call_start",
                        "tool_name": tool_name,
                        "input": args,
                    }
                    yield f"data: {json.dumps({'tool_event': tool_event}, ensure_ascii=False)}\n\n"
                    tool_events.append(tool_event)

                    result, active_skills = await self._execute_tool(tool_name, args, active_skills)

                    is_success = (
                        not result.startswith("[搜索错误]") and
                        not result.startswith("知识库为空") and
                        not result.startswith("未在知识库") and
                        not result.startswith("错误:")
                    )

                    tool_call_response = {
                        "tool": tool_name,
                        "success": is_success,
                        "result": result[:500] + "..." if len(result) > 500 else result,
                    }
                    logger.info("[TOOL CALL] Response:\n%s", json.dumps(tool_call_response, ensure_ascii=False, indent=2))
                    logger.info("-" * 40)

                    tool_result_event = {
                        "type": "tool_call_end",
                        "tool_name": tool_name,
                        "success": is_success,
                        "output": result,
                    }
                    yield f"data: {json.dumps({'tool_event': tool_result_event}, ensure_ascii=False)}\n\n"

                    tool_events.append(tool_result_event)

                    temp_context.append({
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [{
                            "id": tool_call.id,
                            "type": "function",
                            "function": {
                                "name": tool_name,
                                "arguments": tool_call.function.arguments
                            }
                        }]
                    })
                    temp_context.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result,
                    })
            else:
                if assistant_message.content:
                    temp_context.append({
                        "role": "assistant",
                        "content": assistant_message.content,
                    })
                break

        messages = await self._build_messages(conversation_id, temp_context, active_skills)

        request_body = {
            "model": self.model,
            "messages": messages,
            "stream": True,
            "temperature": 0.7,
            "max_tokens": 2000,
            "thinking": {"type": "enabled"},
        }
        logger.info("=" * 80)
        logger.info("[MODEL CALL] Request to model: %s", self.model)
        logger.info("[MODEL CALL] Full request body:\n%s", json.dumps(request_body, ensure_ascii=False, indent=2))
        logger.info("=" * 80)

        try:
            stream = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                stream=True,
                temperature=0.7,
                max_tokens=2000,
                extra_body={"thinking": {"type": "enabled"}},
            )

            full_response = ""
            reasoning_content = ""
            final_round = len(reasoning_rounds) + 1
            async for chunk in stream:
                delta = chunk.choices[0].delta
                
                if hasattr(delta, 'reasoning_content') and delta.reasoning_content:
                    reasoning_content += delta.reasoning_content
                    yield f"data: {json.dumps({'reasoning': delta.reasoning_content, 'round': final_round, 'phase': 'final'}, ensure_ascii=False)}\n\n"
                
                if delta.content:
                    content = delta.content
                    full_response += content
                    yield f"data: {json.dumps({'content': content}, ensure_ascii=False)}\n\n"

            if reasoning_content:
                reasoning_rounds.append({
                    "round": final_round,
                    "phase": "final",
                    "content": reasoning_content
                })

            total_reasoning_content = "\n\n".join([f"【第{r['round']}轮思考 - {r['phase']}】\n{r['content']}" for r in reasoning_rounds])

            self.memory_manager.add_message(
                conversation_id, 
                "assistant", 
                full_response,
                tool_events=tool_events if tool_events else None,
                reasoning_content=total_reasoning_content if total_reasoning_content else None,
                reasoning_rounds=reasoning_rounds if reasoning_rounds else None,
            )

            response_body = {
                "model": self.model,
                "reasoning_content": total_reasoning_content,
                "reasoning_rounds": reasoning_rounds,
                "content": full_response,
                "reasoning_length": len(total_reasoning_content),
                "content_length": len(full_response),
            }
            logger.info("=" * 80)
            logger.info("[MODEL CALL] Response from model: %s", self.model)
            logger.info("[MODEL CALL] Full response body:\n%s", json.dumps(response_body, ensure_ascii=False, indent=2))
            logger.info("=" * 80)

            yield f"data: {json.dumps({'done': True, 'conversation_id': conversation_id, 'tool_events': tool_events, 'reasoning_content': total_reasoning_content, 'reasoning_rounds': reasoning_rounds}, ensure_ascii=False)}\n\n"

        except Exception as e:
            logger.error("[MODEL CALL] Error: %s", str(e))
            yield f"data: {json.dumps({'error': str(e)}, ensure_ascii=False)}\n\n"

    async def _build_messages(
        self,
        conversation_id: str,
        temp_context: List[Dict[str, str]] = None,
        active_skills: List[str] = None,
    ) -> List[Dict]:
        """Build messages list for the LLM."""
        messages = [
            {"role": "system", "content": self.get_system_prompt(active_skills)},
        ]

        history = self.memory_manager.get_context_messages(conversation_id, max_messages=15)
        for msg in history:
            if msg["role"] == "system":
                continue
            messages.append({"role": msg["role"], "content": msg["content"]})

        if temp_context:
            for msg in temp_context:
                if msg.get("tool_calls"):
                    messages.append({
                        "role": "assistant",
                        "content": msg.get("content"),
                        "tool_calls": msg.get("tool_calls")
                    })
                elif msg.get("role") == "tool":
                    messages.append({
                        "role": "tool",
                        "tool_call_id": msg.get("tool_call_id"),
                        "content": msg.get("content")
                    })
                else:
                    messages.append({"role": msg["role"], "content": msg["content"]})

        return messages

    async def chat_sync(
        self,
        message: str,
        conversation_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Process a message and return complete response (non-streaming)."""
        if not conversation_id:
            conversation_id = self.memory_manager.create_conversation()

        full_content = ""

        async for chunk in self.chat(message, conversation_id):
            data = json.loads(chunk.replace("data: ", "").strip())
            if "content" in data:
                full_content += data["content"]

        return {
            "conversation_id": conversation_id,
            "message": full_content,
            "sources": [],
        }

    def get_skills_info(self) -> List[Dict[str, Any]]:
        """Get information about available skills."""
        return [
            {
                "name": props.name,
                "description": props.description,
                "enabled": True,
                "location": props.location,
            }
            for props in self._skill_properties
        ]

    def get_skill_content(self, skill_name: str) -> Optional[str]:
        """Get the full content of a skill."""
        skill = self._get_or_load_skill(skill_name)
        if skill:
            return skill.content
        return None


_agent: Optional[AIAgent] = None


def get_agent(skills_dir: str = "skills", force_reload: bool = False) -> AIAgent:
    """Get or create the global agent instance."""
    global _agent
    if _agent is None or force_reload:
        _agent = AIAgent(skills_dir)
    return _agent
