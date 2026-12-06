#!/usr/bin/env python3
from pathlib import Path
import os

root = Path(os.environ["SOURCE_ROOT"])

def replace(rel, old, new):
    path = root / rel
    text = path.read_text(encoding="utf-8")
    if old not in text:
        # The source archive may already contain an earlier diagnostic stage.
        # Treat an already-applied replacement as success, but still reject drift.
        if new in text:
            print(f"Already applied in {rel}; skipping.")
            return
        preview = old[:180].replace("\\n", "\\n")
        raise SystemExit(f"Expected source text not found in {rel}; replacement is not present. Missing prefix: {preview!r}")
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



# 第三阶段：在 Network Extension 收到消息和实际回包处打点，并把 App 侧回包结果写入导出。
replace(
    "Tunnel/PacketTunnelProvider.swift",
    '    override func handleAppMessage(_ messageData: Data, completionHandler: ((Data?) -> Void)?) {\n',
    '    override func handleAppMessage(_ messageData: Data, completionHandler: ((Data?) -> Void)?) {\n'
    '        let command = String(data: messageData, encoding: .utf8) ?? "<非 UTF-8 消息>"\n'
    '        ProxyLog.info("收到 App 消息：\\(command)")\n'
    '        let reply: (Data?) -> Void = { data in\n'
    '            ProxyLog.info("App 消息回包：\\(command)，\\(data?.count ?? 0) 字节")\n'
    '            completionHandler?(data)\n'
    '        }\n'
)
replace(
    "Tunnel/PacketTunnelProvider.swift",
    '            completionHandler?(Data("ok".utf8))\n',
    '            reply(Data("ok".utf8))\n'
)
replace(
    "Tunnel/PacketTunnelProvider.swift",
    '            completionHandler?(Data("ok".utf8))\n',
    '            reply(Data("ok".utf8))\n'
)
replace(
    "Tunnel/PacketTunnelProvider.swift",
    '            completionHandler?(try? JSONSerialization.data(withJSONObject: lines))\n',
    '            reply(try? JSONSerialization.data(withJSONObject: lines))\n'
)
replace(
    "Tunnel/PacketTunnelProvider.swift",
    '            completionHandler?(try? JSONSerialization.data(withJSONObject: payload))\n',
    '            reply(try? JSONSerialization.data(withJSONObject: payload))\n'
)
replace(
    "Tunnel/PacketTunnelProvider.swift",
    '        let data = try? JSONSerialization.data(withJSONObject: payload)\n'
    '        completionHandler?(data)\n',
    '        let data = try? JSONSerialization.data(withJSONObject: payload)\n'
    '        reply(data)\n'
)
replace(
    "App/TunnelController.swift",
    '        DispatchQueue.main.asyncAfter(deadline: .now() + timeout) {\n'
    '            self.lastProviderMessageFailure = "等待扩展回包超时（\\(Int(timeout)) 秒）"\n'
    '            once.finish(nil)\n'
    '        }\n',
    '        DispatchQueue.main.asyncAfter(deadline: .now() + timeout) {\n'
    '            self.lastProviderMessageFailure = "等待扩展回包超时（\\(Int(timeout)) 秒）"\n'
    '            ProxyLog.info("App 消息超时：\\(command)，\\(Int(timeout)) 秒")\n'
    '            once.finish(nil)\n'
    '        }\n'
)
replace(
    "App/TunnelController.swift",
    '                try session.sendProviderMessage(Data(command.utf8)) { data in once.finish(data) }\n',
    '                try session.sendProviderMessage(Data(command.utf8)) { data in\n'
    '                    ProxyLog.info("App 收到扩展回包：\\(command)，\\(data?.count ?? 0) 字节")\n'
    '                    once.finish(data)\n'
    '                }\n'
)
replace(
    "App/TunnelController.swift",
    '                self.lastProviderMessageFailure = "sendProviderMessage 系统错误：\\((error as NSError).domain) / \\((error as NSError).code) / \\(error.localizedDescription)"\n',
    '                self.lastProviderMessageFailure = "sendProviderMessage 系统错误：\\((error as NSError).domain) / \\((error as NSError).code) / \\(error.localizedDescription)"\n'
    '                ProxyLog.info(self.lastProviderMessageFailure ?? "扩展消息发送失败")\n'
)
replace(
    "App/TunnelController.swift",
    '        out.append("App Group：\\(groupState)    扩展诊断：\\(diagnosticState)")\n',
    '        out.append("App Group：\\(groupState)    扩展诊断：\\(diagnosticState)")\n'
    '        out.append("诊断传输：\\(lastProviderMessageFailure ?? "尚无传输错误记录")")\n'
)

print("Added extension receive/reply tracing and App-side callback logging.")


# 第四阶段：修复超时与回调竞速，并确保扩展序列化失败时返回可诊断的数据。
replace(
    "App/TunnelController.swift",
    '        DispatchQueue.main.asyncAfter(deadline: .now() + timeout) {\n'
    '            self.lastProviderMessageFailure = "等待扩展回包超时（\\(Int(timeout)) 秒）"\n'
    '            ProxyLog.info("App 消息超时：\\(command)，\\(Int(timeout)) 秒")\n'
    '            once.finish(nil)\n'
    '        }\n',
    '        DispatchQueue.main.asyncAfter(deadline: .now() + timeout) {\n'
    '            if once.finish(nil) {\n'
    '                self.lastProviderMessageFailure = "等待扩展回包超时（\\(Int(timeout)) 秒）"\n'
    '                ProxyLog.info("App 消息超时：\\(command)，\\(Int(timeout)) 秒")\n'
    '            }\n'
    '        }\n'
)
replace(
    "App/TunnelController.swift",
    '                try session.sendProviderMessage(Data(command.utf8)) { data in\n'
    '                    ProxyLog.info("App 收到扩展回包：\\(command)，\\(data?.count ?? 0) 字节")\n'
    '                    once.finish(data)\n'
    '                }\n',
    '                try session.sendProviderMessage(Data(command.utf8)) { data in\n'
    '                    if once.finish(data) {\n'
    '                        if let data {\n'
    '                            self.lastProviderMessageFailure = nil\n'
    '                            ProxyLog.info("App 收到扩展回包：\\(command)，\\(data.count) 字节")\n'
    '                        } else {\n'
    '                            self.lastProviderMessageFailure = "扩展回调返回 nil（没有数据）"\n'
    '                            ProxyLog.info("App 收到扩展回包：\\(command)，nil（没有数据）")\n'
    '                        }\n'
    '                    } else {\n'
    '                        ProxyLog.info("App 收到迟到回包：\\(command)，\\(data?.count ?? 0) 字节（已超时结算）")\n'
    '                    }\n'
    '                }\n'
)
replace(
    "App/TunnelController.swift",
    '    func finish(_ value: Data?) {\n'
    '        lock.lock()\n'
    '        if finished {\n'
    '            lock.unlock()\n'
    '            return\n'
    '        }\n'
    '        finished = true\n'
    '        let pending = continuation\n'
    '        continuation = nil\n'
    '        lock.unlock()\n'
    '        pending?.resume(returning: value)\n'
    '    }\n',
    '    @discardableResult\n'
    '    func finish(_ value: Data?) -> Bool {\n'
    '        lock.lock()\n'
    '        if finished {\n'
    '            lock.unlock()\n'
    '            return false\n'
    '        }\n'
    '        finished = true\n'
    '        let pending = continuation\n'
    '        continuation = nil\n'
    '        lock.unlock()\n'
    '        pending?.resume(returning: value)\n'
    '        return true\n'
    '    }\n'
)
replace(
    "Tunnel/PacketTunnelProvider.swift",
    '            let lines = ProxyLog.recentLines(limit: 800)\n'
    '            reply(try? JSONSerialization.data(withJSONObject: lines))\n',
    '            let lines = ProxyLog.recentLines(limit: 800)\n'
    '            let data = (try? JSONEncoder().encode(lines)) ?? Data("[]".utf8)\n'
    '            reply(data)\n'
)
replace(
    "Tunnel/PacketTunnelProvider.swift",
    '            reply(try? JSONSerialization.data(withJSONObject: payload))\n',
    '            let data = (try? JSONSerialization.data(withJSONObject: payload)) ?? Data("{}".utf8)\n'
    '            reply(data)\n'
)
replace(
    "Tunnel/PacketTunnelProvider.swift",
    '        let data = try? JSONSerialization.data(withJSONObject: payload)\n'
    '        reply(data)\n',
    '        let data: Data\n'
    '        do {\n'
    '            data = try JSONSerialization.data(withJSONObject: payload)\n'
    '        } catch {\n'
    '            ProxyLog.error("诊断 JSON 序列化失败：\\(error.localizedDescription)")\n'
    '            data = Data("{\\"diagnosticSerializationError\\":\\"failed\\"}".utf8)\n'
    '        }\n'
    '        reply(data)\n'
)

print("Added one-shot timeout settlement and non-nil diagnostic serialization fallbacks.")


# 第五阶段：每次诊断前重新读取系统 VPN 配置，核对 App 实际使用的 Provider。
replace(
    "App/TunnelController.swift",
    '        if manager == nil { _ = try? await loadOrCreateManager() }\n',
    '        // 优先沿用启动隧道时保存的 manager/session。反复 loadAllFromPreferences 会创建新的\n'
    '        // NETunnelProviderManager 包装对象；在部分系统/签名环境下，新包装对象状态显示 connected，\n'
    '        // 但 sendProviderMessage 不会投递到当前运行的 Provider。只有内存会话不可用时才重新加载。\n'
    '        let currentProviderID = (manager?.protocolConfiguration as? NETunnelProviderProtocol)?.providerBundleIdentifier\n'
    '        if let current = manager, currentProviderID == TunnelConstants.providerBundleIdentifier,\n'
    '           current.connection.status == .connected {\n'
    '            ProxyLog.info("诊断沿用当前 VPN 会话：\\(current.localizedDescription ?? "未命名")，Provider=\\(currentProviderID ?? "缺失")，状态=\\(current.connection.status.rawValue)")\n'
    '        } else {\n'
    '            let storedManagers = (try? await NETunnelProviderManager.loadAllFromPreferences()) ?? []\n'
    '            let matchingManagers = storedManagers.filter { item in\n'
    '                (item.protocolConfiguration as? NETunnelProviderProtocol)?.providerBundleIdentifier == TunnelConstants.providerBundleIdentifier\n'
    '            }\n'
    '            if let selected = matchingManagers.first(where: { $0.connection.status == .connected })\n'
    '                ?? matchingManagers.first(where: { $0.isEnabled })\n'
    '                ?? matchingManagers.first {\n'
    '                self.manager = selected\n'
    '                let providerID = (selected.protocolConfiguration as? NETunnelProviderProtocol)?.providerBundleIdentifier ?? "缺失"\n'
    '                ProxyLog.info("诊断重新加载 VPN 会话：\\(selected.localizedDescription ?? "未命名")，Provider=\\(providerID)，状态=\\(selected.connection.status.rawValue)，匹配配置数=\\(matchingManagers.count)")\n'
    '            } else if manager == nil {\n'
    '                _ = try? await loadOrCreateManager()\n'
    '            }\n'
    '        }\n'
)
replace(
    "App/TunnelController.swift",
    '        out.append("隧道：\\(statusText)    代理范围：\\(scope.displayName)    接管默认路由：\\(takeOverRoute ? "是" : "否")")\n',
    '        out.append("隧道：\\(statusText)    代理范围：\\(scope.displayName)    接管默认路由：\\(takeOverRoute ? "是" : "否")")\n'
    '        let providerID = (manager?.protocolConfiguration as? NETunnelProviderProtocol)?.providerBundleIdentifier ?? "无"\n'
    '        let managerName = manager?.localizedDescription ?? "无"\n'
    '        let managerStatus = manager?.connection.status.rawValue.description ?? "无"\n'
    '        out.append("VPN 会话：\\(managerName)    Provider：\\(providerID)    状态码：\\(managerStatus)")\n'
)
replace(
    "App/TunnelController.swift",
    '        return await withCheckedContinuation { (cont: CheckedContinuation<Data?, Never>) in\n'
    '            once.arm(cont)\n'
    '            do {\n',
    '        return await withCheckedContinuation { (cont: CheckedContinuation<Data?, Never>) in\n'
    '            once.arm(cont)\n'
    '            ProxyLog.info("发送扩展消息：\\(command)，Session 状态码：\\(session.status.rawValue)")\n'
    '            do {\n'
)
replace(
    "Tunnel/PacketTunnelProvider.swift",
    '        let command = String(data: messageData, encoding: .utf8) ?? "<非 UTF-8 消息>"\n'
    '        ProxyLog.info("收到 App 消息：\\(command)")\n'
    '        let reply: (Data?) -> Void = { data in\n'
    '            ProxyLog.info("App 消息回包：\\(command)，\\(data?.count ?? 0) 字节")\n'
    '            completionHandler?(data)\n'
    '        }\n',
    '        let command = String(data: messageData, encoding: .utf8) ?? "<非 UTF-8 消息>"\n'
    '        ProxyLog.info("收到 App 消息：\\(command)，completionHandler=\\(completionHandler == nil ? "nil" : "可用")")\n'
    '        guard let completionHandler else {\n'
    '            ProxyLog.error("App 消息没有 completionHandler：\\(command)，无法回包")\n'
    '            return\n'
    '        }\n'
    '        let reply: (Data?) -> Void = { data in\n'
    '            ProxyLog.info("App 消息回包：\\(command)，\\(data?.count ?? 0) 字节")\n'
    '            completionHandler(data)\n'
    '        }\n'
)
print("Added fresh VPN manager rebinding and explicit provider/session diagnostics.")


# 第六阶段：增加独立 ping-pong 探针，确认 Network Extension 消息通道本身。
replace(
    "Tunnel/PacketTunnelProvider.swift",
    '        if let text = String(data: messageData, encoding: .utf8), text == "resetTraffic" {\n',
    '        if let text = String(data: messageData, encoding: .utf8), text == "ping" {\n'
    '            ProxyLog.info("收到独立 ping 探针")\n'
    '            reply(Data("pong".utf8))\n'
    '            return\n'
    '        }\n'
    '        if let text = String(data: messageData, encoding: .utf8), text == "resetTraffic" {\n'
)
replace(
    "App/TunnelController.swift",
    '    private var lastProviderMessageFailure: String?\n',
    '    private var lastProviderMessageFailure: String?\n'
    '    private var providerPingResult = "尚未测试"\n'
)
replace(
    "App/TunnelController.swift",
    '        // 诊断消息允许较慢的扩展有更多响应时间；上面的锁避免请求重叠。\n'
    '        let response = await providerMessage(session, "diag", timeout: 5)\n',
    '        // 先执行最小 ping 探针，不经过 JSON 和流量统计。\n'
    '        if let ping = await providerMessage(session, "ping", timeout: 5), String(data: ping, encoding: .utf8) == "pong" {\n'
    '            providerPingResult = "成功（收到 pong）"\n'
    '        } else {\n'
    '            providerPingResult = "失败：\\(lastProviderMessageFailure ?? "未收到 pong")"\n'
    '        }\n'
    '        // 诊断消息允许较慢的扩展有更多响应时间；上面的锁避免请求重叠。\n'
    '        let response = await providerMessage(session, "diag", timeout: 5)\n'
)
replace(
    "App/TunnelController.swift",
    '        out.append("诊断传输：\\(lastProviderMessageFailure ?? "尚无传输错误记录")")\n',
    '        out.append("扩展消息探针：\\(providerPingResult)")\n'
    '        out.append("诊断传输：\\(lastProviderMessageFailure ?? "尚无传输错误记录")")\n'
)
print("Added independent ping-pong message channel probe.")


# 第七阶段：用 Darwin notify 跨进程回传扩展侧事件，不依赖 App Group。
replace(
    "Tunnel/PacketTunnelProvider.swift",
    'import NetworkExtension\n',
    'import NetworkExtension\nimport Darwin\n'
)
replace(
    "App/TunnelController.swift",
    'import UIKit\n',
    'import UIKit\nimport Darwin\n'
)
replace(
    "Tunnel/PacketTunnelProvider.swift",
    '    override func startTunnel(options: [String: NSObject]?, completionHandler: @escaping (Error?) -> Void) {\n',
    '    override func startTunnel(options: [String: NSObject]?, completionHandler: @escaping (Error?) -> Void) {\n'
    '        "app.sapodilla5177.pomegranate3482.provider.lifecycle.start".withCString { _ = notify_post($0) }\n'
)
replace(
    "Tunnel/PacketTunnelProvider.swift",
    '    override func stopTunnel(with reason: NEProviderStopReason, completionHandler: @escaping () -> Void) {\n',
    '    override func stopTunnel(with reason: NEProviderStopReason, completionHandler: @escaping () -> Void) {\n'
    '        "app.sapodilla5177.pomegranate3482.provider.lifecycle.stop".withCString { _ = notify_post($0) }\n'
)
replace(
    "Tunnel/PacketTunnelProvider.swift",
    '        let command = String(data: messageData, encoding: .utf8) ?? "<非 UTF-8 消息>"\n',
    '        "app.sapodilla5177.pomegranate3482.provider.message.received".withCString { _ = notify_post($0) }\n'
    '        let command = String(data: messageData, encoding: .utf8) ?? "<非 UTF-8 消息>"\n'
)
replace(
    "Tunnel/PacketTunnelProvider.swift",
    '            ProxyLog.info("App 消息回包：\\(command)，\\(data?.count ?? 0) 字节")\n'
    '            completionHandler(data)\n',
    '            ProxyLog.info("App 消息回包：\\(command)，\\(data?.count ?? 0) 字节")\n'
    '            "app.sapodilla5177.pomegranate3482.provider.message.reply".withCString { _ = notify_post($0) }\n'
    '            completionHandler(data)\n'
)
replace(
    "App/TunnelController.swift",
    '    private var providerPingResult = "尚未测试"\n',
    '    private var providerPingResult = "尚未测试"\n'
    '    private var providerMessageReceivedCount = 0\n'
    '    private var providerReplyInvokedCount = 0\n'
    '    private var providerStartCount = 0\n'
    '    private var providerStopCount = 0\n'
    '    private var providerSignalTokens: [Int32] = []\n'
)
replace(
    "App/TunnelController.swift",
    '    init() {\n',
    '    private func registerProviderMessageSignals() {\n'
    '        let signals: [(String, Int)] = [\n'
    '            ("app.sapodilla5177.pomegranate3482.provider.message.received", 0),\n'
    '            ("app.sapodilla5177.pomegranate3482.provider.message.reply", 1),\n'
    '            ("app.sapodilla5177.pomegranate3482.provider.lifecycle.start", 2),\n'
    '            ("app.sapodilla5177.pomegranate3482.provider.lifecycle.stop", 3)\n'
    '        ]\n'
    '        for (name, kind) in signals {\n'
    '            var token: Int32 = 0\n'
    '            let status = name.withCString { notify_register_dispatch($0, &token, DispatchQueue.main) { [weak self] _ in\n'
    '                guard let self else { return }\n'
    '                switch kind {\n'
    '                case 0: self.providerMessageReceivedCount += 1\n'
    '                case 1: self.providerReplyInvokedCount += 1\n'
    '                case 2: self.providerStartCount += 1\n'
    '                case 3: self.providerStopCount += 1\n'
    '                default: break\n'
    '                }\n'
    '            } }\n'
    '            if status == 0 { providerSignalTokens.append(token) }\n'
    '            else { ProxyLog.error("注册扩展 Darwin 信号失败：\\(name)，状态=\\(status)") }\n'
    '        }\n'
    '    }\n'
    '\n'
    '    init() {\n'
)
replace(
    "App/TunnelController.swift",
    '        config = ConfigStore.load(profile: activeProfile)\n',
    '        config = ConfigStore.load(profile: activeProfile)\n'
    '        registerProviderMessageSignals()\n'
)

replace(
    "App/TunnelController.swift",
    '        if let ping = await providerMessage(session, "ping", timeout: 5), String(data: ping, encoding: .utf8) == "pong" {\n',
    '        let receivedBeforePing = providerMessageReceivedCount\n'
    '        let repliesBeforePing = providerReplyInvokedCount\n'
    '        if let ping = await providerMessage(session, "ping", timeout: 5), String(data: ping, encoding: .utf8) == "pong" {\n'
)
replace(
    "App/TunnelController.swift",
    '            providerPingResult = "失败：\\(lastProviderMessageFailure ?? "未收到 pong")"\n'
    '        }\n',
    '            try? await Task.sleep(nanoseconds: 250_000_000)\n'
    '            let received = providerMessageReceivedCount - receivedBeforePing\n'
    '            let replies = providerReplyInvokedCount - repliesBeforePing\n'
    '            providerPingResult = "失败：\\(lastProviderMessageFailure ?? "未收到 pong")；扩展收到信号 +\\(received)，调用回包 +\\(replies)"\n'
    '        }\n'
)
replace(
    "App/TunnelController.swift",
    '        out.append("扩展消息探针：\\(providerPingResult)")\n',
    '        out.append("扩展消息探针：\\(providerPingResult)")\n'
    '        out.append("扩展进程信号：启动 \\(providerStartCount) 次 / 停止 \\(providerStopCount) 次 / 收到消息 \\(providerMessageReceivedCount) 次 / 调用回包 \\(providerReplyInvokedCount) 次（Darwin 通知，不依赖 App Group）")\n'
)
print("Added App Group-independent Darwin notifications for provider lifecycle, message receipt and reply invocation.")


# 第八阶段：显式声明 Darwin notify C 符号，避免 Swift SDK 未导出函数名。
replace(
    "Tunnel/PacketTunnelProvider.swift",
    "import Darwin\n",
    "import Darwin\n"
    + '@_silgen_name("notify_post") private func c_notify_post(_ name: UnsafePointer<CChar>) -> Int32\n'
)
replace(
    "App/TunnelController.swift",
    "import Darwin\n",
    "import Darwin\n"
    + '@_silgen_name("notify_post") private func c_notify_post(_ name: UnsafePointer<CChar>) -> Int32\n'
    + '@_silgen_name("notify_register_dispatch") private func c_notify_register_dispatch(_ name: UnsafePointer<CChar>, _ token: UnsafeMutablePointer<Int32>, _ queue: DispatchQueue, _ handler: @escaping @convention(block) (Int32) -> Void) -> Int32\n'
)
replace("Tunnel/PacketTunnelProvider.swift", '"app.sapodilla5177.pomegranate3482.provider.lifecycle.start".withCString { _ = notify_post($0) }', '"app.sapodilla5177.pomegranate3482.provider.lifecycle.start".withCString { _ = c_notify_post($0) }')
replace("Tunnel/PacketTunnelProvider.swift", '"app.sapodilla5177.pomegranate3482.provider.lifecycle.stop".withCString { _ = notify_post($0) }', '"app.sapodilla5177.pomegranate3482.provider.lifecycle.stop".withCString { _ = c_notify_post($0) }')
replace("Tunnel/PacketTunnelProvider.swift", '"app.sapodilla5177.pomegranate3482.provider.message.received".withCString { _ = notify_post($0) }', '"app.sapodilla5177.pomegranate3482.provider.message.received".withCString { _ = c_notify_post($0) }')
replace("Tunnel/PacketTunnelProvider.swift", '"app.sapodilla5177.pomegranate3482.provider.message.reply".withCString { _ = notify_post($0) }', '"app.sapodilla5177.pomegranate3482.provider.message.reply".withCString { _ = c_notify_post($0) }')
replace("App/TunnelController.swift", "notify_register_dispatch($0, &token, DispatchQueue.main)", "c_notify_register_dispatch($0, &token, DispatchQueue.main)")
print("Declared Darwin notify C APIs explicitly for Swift.")



# 第九阶段：当前内存 Session 的 ping 失败时，使用重新加载的系统 VPN Manager 做对照探针。
# 这一步只用于定位消息通道，不改动网关、代理或隧道路由。
replace(
    "App/TunnelController.swift",
    '    private var providerPingResult = "尚未测试"\n',
    '    private var providerPingResult = "尚未测试"\n'
    '    private var providerReloadedSessionPingResult = "未测试"\n'
)
replace(
    "App/TunnelController.swift",
    '        if let ping = await providerMessage(session, "ping", timeout: 5), String(data: ping, encoding: .utf8) == "pong" {\n'
    '            providerPingResult = "成功（收到 pong）"\n'
    '        } else {\n'
    '            try? await Task.sleep(nanoseconds: 250_000_000)\n'
    '            let received = providerMessageReceivedCount - receivedBeforePing\n'
    '            let replies = providerReplyInvokedCount - repliesBeforePing\n'
    '            providerPingResult = "失败：\\(lastProviderMessageFailure ?? "未收到 pong")；扩展收到信号 +\\(received)，调用回包 +\\(replies)"\n'
    '        }\n',
    '        if let ping = await providerMessage(session, "ping", timeout: 5), String(data: ping, encoding: .utf8) == "pong" {\n'
    '            providerPingResult = "成功（收到 pong）"\n'
    '            providerReloadedSessionPingResult = "无需对照（当前会话已成功）"\n'
    '        } else {\n'
    '            try? await Task.sleep(nanoseconds: 250_000_000)\n'
    '            let received = providerMessageReceivedCount - receivedBeforePing\n'
    '            let replies = providerReplyInvokedCount - repliesBeforePing\n'
    '            providerPingResult = "失败：\\(lastProviderMessageFailure ?? "未收到 pong")；扩展收到信号 +\\(received)，调用回包 +\\(replies)"\n'
    '            let freshManagers = (try? await NETunnelProviderManager.loadAllFromPreferences()) ?? []\n'
    '            let freshManager = freshManagers.first {\n'
    '                ($0.protocolConfiguration as? NETunnelProviderProtocol)?.providerBundleIdentifier == TunnelConstants.providerBundleIdentifier\n'
    '                    && $0.connection.status == .connected\n'
    '            }\n'
    '            if let freshManager, let freshSession = freshManager.connection as? NETunnelProviderSession {\n'
    '                providerReloadedSessionPingResult = "已重载 Session（状态=\\(freshSession.status.rawValue)，配置数=\\(freshManagers.count)）"\n'
    '                if let pong = await providerMessage(freshSession, "ping", timeout: 5), String(data: pong, encoding: .utf8) == "pong" {\n'
    '                    providerReloadedSessionPingResult += "；成功（收到 pong）"\n'
    '                } else {\n'
    '                    providerReloadedSessionPingResult += "；失败（\\(lastProviderMessageFailure ?? "无回包")）"\n'
    '                }\n'
    '            } else {\n'
    '                providerReloadedSessionPingResult = "无法取得状态为 connected 的新 Session（匹配配置数=\\(freshManagers.count)）"\n'
    '            }\n'
    '        }\n'
)
replace(
    "App/TunnelController.swift",
    '        out.append("扩展消息探针：\\(providerPingResult)")\n',
    '        out.append("扩展消息探针：\\(providerPingResult)")\n'
    '        out.append("重新加载 Session 对照：\\(providerReloadedSessionPingResult)")\n'
)
print("Added a sequential fresh-Session ping comparison after the active Session ping fails.")








# 第十阶段：串行化所有 sendProviderMessage 调用。
controller_path = root / "App/TunnelController.swift"
controller_text = controller_path.read_text(encoding="utf-8")
if "providerMessageInFlight" not in controller_text:
    class_marker = "TunnelController: ObservableObject"
    if class_marker not in controller_text:
        candidates = [line for line in controller_text.splitlines() if "class " in line and "TunnelController" in line]
        raise SystemExit(f"Cannot locate TunnelController declaration. Candidates: {candidates[:5]}")
    class_pos = controller_text.index(class_marker)
    class_open = controller_text.index("{", class_pos) + 1
    controller_text = controller_text[:class_open] + """
    /// 串行化 Network Extension 消息，避免并发 sendProviderMessage。
    private var providerMessageInFlight = false
    private var providerMessageWaiters: [CheckedContinuation<Void, Never>] = []
""" + controller_text[class_open:]
if "private func acquireProviderMessageSlot()" not in controller_text:
    method_marker = "    private func providerMessage(_ session: NETunnelProviderSession,"
    if method_marker not in controller_text:
        candidates = [line for line in controller_text.splitlines() if "providerMessage(" in line and "func " in line]
        raise SystemExit(f"Cannot locate providerMessage method. Candidates: {candidates[:5]}")
    method_pos = controller_text.index(method_marker)
    helpers = """    private func acquireProviderMessageSlot() async {
        if !providerMessageInFlight {
            providerMessageInFlight = true
            return
        }
        await withCheckedContinuation { (continuation: CheckedContinuation<Void, Never>) in
            providerMessageWaiters.append(continuation)
        }
    }

    private func releaseProviderMessageSlot() {
        if !providerMessageWaiters.isEmpty {
            let next = providerMessageWaiters.removeFirst()
            next.resume()
        } else {
            providerMessageInFlight = false
        }
    }

"""
    controller_text = controller_text[:method_pos] + helpers + controller_text[method_pos:]
signature_tail = "timeout: TimeInterval) async -> Data? {"
method_pos = controller_text.index("    private func providerMessage(_ session: NETunnelProviderSession,")
body_pos = controller_text.index(signature_tail, method_pos) + len(signature_tail)
if "await acquireProviderMessageSlot()" not in controller_text[body_pos:body_pos + 180]:
    controller_text = (controller_text[:body_pos] +
        "\n        await acquireProviderMessageSlot()" +
        "\n        defer { releaseProviderMessageSlot() }" +
        controller_text[body_pos:])
controller_path.write_text(controller_text, encoding="utf-8")
print("Added FIFO async serialization for Network Extension provider messages.")


# 第十一步：启动 watchdog 超时不能伪报成功。让系统得到明确启动错误，
# 避免 UI 显示 connected 但 startTunnel 实际尚未完成。
replace(
    "Tunnel/PacketTunnelProvider.swift",
    "enum TunnelError: LocalizedError {\n    case invalidConfig([String])\n",
    "enum TunnelError: LocalizedError {\n    case invalidConfig([String])\n    case startupTimeout\n"
)
replace(
    "Tunnel/PacketTunnelProvider.swift",
    '        case .invalidConfig(let issues):\n            return "配置校验未通过：\\n" + issues.joined(separator: "\\n")\n',
    '        case .invalidConfig(let issues):\n            return "配置校验未通过：\\n" + issues.joined(separator: "\\n")\n'
    '        case .startupTimeout:\n            return "VPN 扩展启动超过 15 秒，未完成代理监听或网络设置；已取消本次启动，避免误报已连接。"\n'
)
replace(
    "Tunnel/PacketTunnelProvider.swift",
    "    private static let startupDeadline: TimeInterval = 6\n",
    "    private static let startupDeadline: TimeInterval = 15\n"
)
replace(
    "Tunnel/PacketTunnelProvider.swift",
    '        let watchdog = DispatchWorkItem {\n'
    '            ProxyLog.error("启动超过 \\(Int(Self.startupDeadline)) 秒，先让隧道就绪（代理可能未就绪）")\n'
    '            finish.call(nil)\n'
    '        }\n',
    '        let watchdog = DispatchWorkItem {\n'
    '            ProxyLog.error("启动超过 \\(Int(Self.startupDeadline)) 秒仍未完成，返回启动超时错误，不再伪报成功")\n'
    '            finish.call(TunnelError.startupTimeout)\n'
    '        }\n'
)
print("Changed startup watchdog to fail explicitly after 15 seconds instead of reporting a false connected state.")


# 第十二阶段：App 重启后重新加载 VPN Manager，避免把恢复出来的包装对象
# 误当成本进程 startVPNTunnel() 时持有的活动会话句柄。
import re
replace(
    "App/TunnelController.swift",
    '    private var manager: NETunnelProviderManager?\n',
    '    private var manager: NETunnelProviderManager?\n'
    '    /// 仅本进程调用 startVPNTunnel() 后为 true；重启恢复的 Manager 需要重新加载。\n'
    '    private var managerStartedTunnelInThisProcess = false\n'
)
replace(
    "App/TunnelController.swift",
    '            try manager.connection.startVPNTunnel()\n'
    '            refreshStatus()\n',
    '            try manager.connection.startVPNTunnel()\n'
    '            managerStartedTunnelInThisProcess = true\n'
    '            refreshStatus()\n'
)
controller_path = root / "App/TunnelController.swift"
controller_text = controller_path.read_text(encoding="utf-8")
pattern = r'        // v85：App 被杀后重启时 manager 可能是 nil，先自己重新加载一次，不再干等。\n.*?(?=        guard let manager, let session = manager.connection as\? NETunnelProviderSession else \{)'
replacement = """        // 只有本进程刚刚启动的隧道才沿用内存中的 Manager。
        // App 重启后 refresh() 得到的是从偏好设置恢复的包装对象；即使 status 显示 connected，
        // 也必须重新加载该配置，再从新对象取得 Session。
        if managerStartedTunnelInThisProcess,
           let current = manager,
           (current.protocolConfiguration as? NETunnelProviderProtocol)?.providerBundleIdentifier == TunnelConstants.providerBundleIdentifier,
           current.connection.status == .connected {
            ProxyLog.info("诊断沿用本进程启动的 VPN 会话：\\(current.localizedDescription ?? "未命名")，状态=\\(current.connection.status.rawValue)")
        } else {
            let storedManagers = (try? await NETunnelProviderManager.loadAllFromPreferences()) ?? []
            let matchingManagers = storedManagers.filter {
                ($0.protocolConfiguration as? NETunnelProviderProtocol)?.providerBundleIdentifier == TunnelConstants.providerBundleIdentifier
            }
            if let selected = matchingManagers.first(where: { $0.connection.status == .connected })
                ?? matchingManagers.first(where: { $0.isEnabled })
                ?? matchingManagers.first {
                try? await selected.loadFromPreferences()
                self.manager = selected
                managerStartedTunnelInThisProcess = false
                let providerID = (selected.protocolConfiguration as? NETunnelProviderProtocol)?.providerBundleIdentifier ?? "缺失"
                ProxyLog.info("诊断重新加载系统 VPN 配置：\\(selected.localizedDescription ?? "未命名")，Provider=\\(providerID)，状态=\\(selected.connection.status.rawValue)，匹配配置数=\\(matchingManagers.count)")
            } else if manager == nil {
                self.manager = try? await loadOrCreateManager()
                managerStartedTunnelInThisProcess = false
            }
        }
"""
controller_text, count = re.subn(pattern, replacement, controller_text, count=1, flags=re.S)
if count != 1:
    raise SystemExit(f"Could not patch restored VPN Manager flow; matches={count}")
controller_path.write_text(controller_text, encoding="utf-8")
print("Added explicit VPN Manager reload after App relaunch.")


# 第十三阶段：诊断探针优先使用刚从系统偏好设置重新加载的 Manager/Session。
# 使用明确文本边界定位，避免正则转义导致补丁未命中。
controller_path = root / "App/TunnelController.swift"
controller_text = controller_path.read_text(encoding="utf-8")
start_marker = "        // 只有本进程刚刚启动的隧道才沿用内存中的 Manager。"
end_marker = "        guard let manager, let session = manager.connection as? NETunnelProviderSession else {"
start = controller_text.find(start_marker)
end = controller_text.find(end_marker, start + len(start_marker)) if start >= 0 else -1
if start < 0 or end < 0:
    raise SystemExit(f"Could not locate Session selection block by exact boundaries: start={start}, end={end}")
replacement = """        // 每次诊断先从系统偏好设置重新取得 Manager，避免沿用过期的 Session 包装对象。
        let storedManagers = (try? await NETunnelProviderManager.loadAllFromPreferences()) ?? []
        let matchingManagers = storedManagers.filter {
            ($0.protocolConfiguration as? NETunnelProviderProtocol)?.providerBundleIdentifier == TunnelConstants.providerBundleIdentifier
        }
        if let selected = matchingManagers.first(where: { $0.connection.status == .connected }) {
            try? await selected.loadFromPreferences()
            self.manager = selected
            managerStartedTunnelInThisProcess = false
            ProxyLog.info("诊断使用刚重载的 VPN Session：\\(selected.localizedDescription ?? "未命名")，状态=\\(selected.connection.status.rawValue)，匹配配置数=\\(matchingManagers.count)")
        } else if let current = manager,
                  (current.protocolConfiguration as? NETunnelProviderProtocol)?.providerBundleIdentifier == TunnelConstants.providerBundleIdentifier,
                  current.connection.status == .connected {
            ProxyLog.info("系统重载未返回 connected 项，暂用当前 VPN Session：\\(current.localizedDescription ?? "未命名")")
        } else if let selected = matchingManagers.first(where: { $0.isEnabled }) ?? matchingManagers.first {
            try? await selected.loadFromPreferences()
            self.manager = selected
            managerStartedTunnelInThisProcess = false
            ProxyLog.info("诊断重载 VPN 配置但当前非连接状态：\\(selected.connection.status.rawValue)，匹配配置数=\\(matchingManagers.count)")
        }
"""
controller_text = controller_text[:start] + replacement + controller_text[end:]
controller_path.write_text(controller_text, encoding="utf-8")
print("Diagnostic now prefers a freshly reloaded connected VPN Session.")
