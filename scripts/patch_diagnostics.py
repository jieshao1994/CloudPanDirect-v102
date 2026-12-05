#!/usr/bin/env python3
from pathlib import Path
import os

root = Path(os.environ["SOURCE_ROOT"])

def replace(rel, old, new):
    path = root / rel
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"Expected source text not found in {rel}; refusing partial patch")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")

replace(
    "App/TunnelController.swift",
    '    private var trafficPolling = false\n',
    '    private var trafficPolling = false\n'
    '    /// 防止定时刷新与手动刷新同时向扩展发送诊断请求。\n'
    '    private var diagnosticsRefreshing = false\n'
)

replace(
    "App/TunnelController.swift",
    '    func refreshDiagnostics() async {\n'
    '        // v85：App 被杀后重启时 manager 可能是 nil，先自己重新加载一次，不再干等。\n',
    '    func refreshDiagnostics() async {\n'
    '        guard !diagnosticsRefreshing else { return }\n'
    '        diagnosticsRefreshing = true\n'
    '        defer { diagnosticsRefreshing = false }\n'
    '        // v85：App 被杀后重启时 manager 可能是 nil，先自己重新加载一次，不再干等。\n'
)

replace(
    "App/TunnelController.swift",
    '        let response = await providerMessage(session, "diag", timeout: 3)\n',
    '        // 诊断消息允许较慢的扩展有更多响应时间；上面的锁避免请求重叠。\n'
    '        let response = await providerMessage(session, "diag", timeout: 5)\n'
)

replace(
    "App/TunnelController.swift",
    '        out.append("App Group：\\(appGroupAvailable ? "可用" : "不可用")    扩展运行：\\(d?.running == true ? "是" : "否")")\n',
    '        let diagnosticState = diagnosticsNote != nil\n'
    '            ? "未收到诊断回包（不能据此判断扩展已停止）"\n'
    '            : (d?.running == true ? "已响应（运行中）" : "已响应（未运行）")\n'
    '        let groupState = appGroupAvailable\n'
    '            ? "可用"\n'
    '            : "不可用（配置由隧道配置内联下发；日志可能仅保存在扩展内存）"\n'
    '        out.append("App Group：\\(groupState)    扩展诊断：\\(diagnosticState)")\n'
)

replace(
    "App/TunnelController.swift",
    '            return "隧道已连接，但扩展没返回诊断：可能是刚启动还没就绪，等 2 秒再试；若一直为空，说明扩展进程异常退出，请在系统「设置 → 通用 → VPN 与设备管理」里看是否有报错，或删掉旧 VPN 配置后重连。"\n',
    '            return "系统 VPN 显示已连接，但诊断请求暂未收到回包；这不等于扩展已经停止，也不代表 VPN 已断开。稍后重试；若持续无回包，再检查系统「设置 → 通用 → VPN 与设备管理」中的 VPN 配置。"\n'
)

replace(
    "App/ContentView.swift",
    '                        Text("App Group：\\(controller.appGroupAvailable ? "可用" : "不可用")")\n'
    '                        Text("扩展运行：\\(d.running ? "是" : "否")")\n',
    '                        Text("App Group：\\(controller.appGroupAvailable ? "可用" : "不可用（本次配置由隧道配置内联下发）")")\n'
    '                        Text("扩展诊断：\\(controller.diagnosticsNote == nil ? (d.running ? "已响应（运行中）" : "已响应（未运行）") : "未收到回包（不能据此判断扩展已停止）")")\n'
)

replace(
    "App/ContentView.swift",
    '                            Text("\\(d.running ? "最近错误" : "扩展响应")：\\(d.lastError)")\n',
    '                            Text("\\(controller.diagnosticsNote == nil ? "最近错误" : "诊断说明")：\\(d.lastError)")\n'
)

print("Applied diagnostic status wording and timeout guard.")

# 第二阶段：区分 sendProviderMessage 的系统错误与真正的等待超时，便于定位无回包原因。
replace(
    "App/TunnelController.swift",
    '    private var diagnosticsRefreshing = false\n',
    '    private var diagnosticsRefreshing = false\n'
    '    /// 最近一次扩展消息传输失败原因（系统错误或等待超时）。\n'
    '    private var lastProviderMessageFailure: String?\n'
)

replace(
    "App/TunnelController.swift",
    '        let once = ProviderMessageOnce()\n'
    '        DispatchQueue.main.asyncAfter(deadline: .now() + timeout) { once.finish(nil) }\n',
    '        let once = ProviderMessageOnce()\n'
    '        lastProviderMessageFailure = nil\n'
    '        DispatchQueue.main.asyncAfter(deadline: .now() + timeout) {\n'
    '            self.lastProviderMessageFailure = "等待扩展回包超时（\\(Int(timeout)) 秒）"\n'
    '            once.finish(nil)\n'
    '        }\n'
)

replace(
    "App/TunnelController.swift",
    '            } catch {\n'
    '                once.finish(nil)\n'
    '            }\n',
    '            } catch {\n'
    '                self.lastProviderMessageFailure = "sendProviderMessage 系统错误：\\((error as NSError).domain) / \\((error as NSError).code) / \\(error.localizedDescription)"\n'
    '                once.finish(nil)\n'
    '            }\n'
)

replace(
    "App/TunnelController.swift",
    '                                                        note: "扩展 3 秒没回诊断")\n',
    '                                                        note: lastProviderMessageFailure ?? "扩展诊断请求无回包")\n'
)

replace(
    "App/TunnelController.swift",
    '            diagnosticsNote = response == nil ? "扩展 3 秒没回诊断（隧道可能正在重启）" : "扩展回的诊断解析失败"\n',
    '            let transportFailure = lastProviderMessageFailure ?? "扩展没有返回数据"\n'
    '            diagnosticsNote = response == nil\n'
    '                ? "\\(transportFailure)；NETunnelProviderSession 状态码：\\(session.status.rawValue)"\n'
    '                : "扩展回的诊断解析失败"\n'
)

print("Added provider-message transport diagnostics.")
