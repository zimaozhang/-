"""
runtime_v0.py — 教学版 Agent Runtime
不依赖任何第三方库，演示 model → tool_call → tool_result → model 循环
"""

MAX_STEPS = 5


# ── 1. 工具 ──────────────────────────────────────────────
def get_weather(city: str) -> str:
    """返回假天气数据"""
    fake_db = {
        "上海": "28°C，小雨",
        "北京": "31°C，晴",
    }
    return fake_db.get(city, f"未找到 {city} 的天气数据")


# ── 2. 模拟 LLM ──────────────────────────────────────────
def fake_model(messages: list) -> dict:
    """
    模拟 LLM 的决策：
    - 消息里没有 tool_result → 返回 tool_call
    - 消息里有 tool_result   → 返回 final answer
    """
    # 检查是否已经拿到工具结果
    has_tool_result = any(
        msg.get("role") == "tool" for msg in messages
    )

    if not has_tool_result:
        # 第一次调用：假装 LLM 想查上海天气
        return {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": "call_001",
                    "function": {
                        "name": "get_weather",
                        "arguments": '{"city": "上海"}',
                    },
                }
            ],
        }
    else:
        # 第二次调用：根据 tool_result 生成最终回复
        tool_result = next(
            msg["content"] for msg in messages if msg.get("role") == "tool"
        )
        return {
            "role": "assistant",
            "content": f"根据查询结果，{tool_result}。请问还有什么可以帮您的？",
        }


# ── 3. Runtime ───────────────────────────────────────────
def run_agent(user_input: str) -> str:
    """Agent 运行时循环：model → tool call → execute → tool result → model"""
    messages = [{"role": "user", "content": user_input}]
    step = 0

    while step < MAX_STEPS:
        step += 1
        print(f"\n{'─' * 40}")
        print(f"[Step {step}/{MAX_STEPS}] 调用模型...")

        # 调用模型
        response = fake_model(messages)
        messages.append(response)

        # 如果模型返回了文本回复，说明是 final answer
        if response.get("content"):
            print(f"[Step {step}/{MAX_STEPS}] 模型返回最终回复:")
            print(f"  {response['content']}")
            return response["content"]

        # 否则处理 tool_calls
        tool_calls = response.get("tool_calls", [])
        for tc in tool_calls:
            name = tc["function"]["name"]
            args = eval(tc["function"]["arguments"])  # 教学用途，实际请用 json.loads
            print(f"[Step {step}/{MAX_STEPS}] 模型请求调用工具: {name}({args})")

            # 执行工具
            if name == "get_weather":
                result = get_weather(**args)

            print(f"[Step {step}/{MAX_STEPS}] 工具返回: {result}")

            # 将 tool_result 追加到消息列表
            messages.append({
                "role": "tool",
                "tool_call_id": tc["id"],
                "content": result,
            })

    print(f"\n[!] 超过最大步数 {MAX_STEPS}，终止循环")
    return "抱歉，处理超时。"


# ── 入口 ─────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 40)
    print("Agent Runtime v0 — 教学演示")
    print("=" * 40)

    final = run_agent("帮我查一下上海的天气")
    print(f"\n{'=' * 40}")
    print(f"【最终输出】\n{final}")
