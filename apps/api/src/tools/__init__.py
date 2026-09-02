"""Function Calling 工具层。

学习 Agent 通过 Function Calling 在运行时自主决定调用哪些工具：
- ask_user: 多轮澄清（把模糊需求收敛为结构化约束）
- search_knowledge: RAG 检索真实知识库
- web_search: 联网搜索（Tavily），获取最新权威网页信息
- validate_plan: 确定性校验计划（DAG/入口/权重）
"""

from .dispatcher import ToolDispatcher
from .runtime import Evidence, ToolResult
from .tool_spec import ToolSpec

__all__ = ["ToolSpec", "ToolDispatcher", "Evidence", "ToolResult"]
