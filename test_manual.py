#!/usr/bin/env python3
import asyncio
import json
import subprocess
import sys

async def test_mcp_server():
    print("启动MCP服务器...")
    proc = await asyncio.create_subprocess_exec(
        sys.executable, "-m", "memory_mcp",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        cwd="/app/auto-mcp-upload/data/8325"
    )

    await asyncio.sleep(2)

    if proc.returncode is not None:
        print(f"服务器启动失败: {await proc.stderr.read()}")
        return False

    print("服务器启动成功")

    def send_request(method, params=None, request_id=1):
        req = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": method
        }
        if params is not None:
            req["params"] = params
        line = json.dumps(req) + "\n"
        proc.stdin.write(line.encode())
        proc.stdin.drain()

    def send_notification(method, params=None):
        notif = {
            "jsonrpc": "2.0",
            "method": method
        }
        if params is not None:
            notif["params"] = params
        line = json.dumps(notif) + "\n"
        proc.stdin.write(line.encode())
        proc.stdin.drain()

    async def read_response(timeout=30):
        try:
            line = await asyncio.wait_for(proc.stdout.readline(), timeout=timeout)
            if not line:
                return None
            line_str = line.decode().strip()
            if line_str.startswith('{'):
                return json.loads(line_str)
        except asyncio.TimeoutError:
            print(f"读取响应超时")
        return None

    # 1. 发送initialize请求
    print("发送initialize请求...")
    send_request("initialize", {
        "protocolVersion": "2024-11-05",
        "capabilities": {
            "tools": {}
        },
        "clientInfo": {
            "name": "test-client",
            "version": "1.0.0"
        }
    }, request_id=1)

    resp = await read_response()
    if not resp or "error" in resp:
        print(f"初始化失败: {resp}")
        return False
    print("初始化成功")

    # 2. 发送initialized通知
    print("发送initialized通知...")
    send_notification("initialized")

    # 3. 发送tools/list请求
    print("发送tools/list请求...")
    send_request("tools/list", {}, request_id=2)

    resp = await read_response(timeout=60)
    if not resp:
        print("tools/list请求超时")
        return False
    if "error" in resp:
        print(f"tools/list失败: {resp['error']}")
        return False
    if "result" in resp and "tools" in resp["result"]:
        tools = resp["result"]["tools"]
        print(f"成功获取到 {len(tools)} 个工具:")
        for tool in tools:
            print(f"  - {tool.get('name')}: {tool.get('description')}")
        return True

    print("响应格式不正确")
    return False

async def main():
    try:
        success = await test_mcp_server()
        if success:
            print("\n测试成功！")
            sys.exit(0)
        else:
            print("\n测试失败！")
            sys.exit(1)
    finally:
        proc.terminate()
        await proc.wait()

if __name__ == "__main__":
    proc = None
    try:
        asyncio.run(main())
    except Exception as e:
        print(f"错误: {e}")
        sys.exit(1)