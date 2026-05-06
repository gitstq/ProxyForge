# 🌐 ProxyForge

**Lightweight Intelligent Web Proxy Engine CLI | 轻量级智能Web代理引擎CLI工具**

[English](#english) | [简体中文](#简体中文) | [繁體中文](#繁體中文)

---

<a href="https://github.com/gitstq/ProxyForge"><img src="https://img.shields.io/badge/version-v1.0.0-blue.svg" alt="Version"></a>
<a href="https://github.com/gitstq/ProxyForge/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-MIT-green.svg" alt="License"></a>
<a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/python-3.8+-yellow.svg" alt="Python"></a>
<img src="https://img.shields.io/badge/dependencies-zero-red.svg" alt="Zero Dependencies">

---

## 简体中文

### 🎉 项目介绍

ProxyForge 是一款**轻量级智能Web代理引擎**，专为开发者日常调试和测试场景设计。它能够帮助你轻松绕过 CORS 跨域限制、移除 CSP 内容安全策略、注入自定义脚本、录制和回放 HTTP 请求——所有这一切，**零外部依赖**，纯 Python 标准库实现。

**💡 灵感来源**：在 Web 开发过程中，开发者经常遇到跨域请求被阻止、内容安全策略限制嵌入、需要调试第三方 API 响应等痛点。ProxyForge 旨在提供一个开箱即用、功能丰富的本地代理工具，让这些常见问题迎刃而解。

**✨ 自研差异化亮点**：
- 🚫 **零外部依赖** — 纯 Python 标准库实现，无需安装任何第三方包
- 🎯 **正则表达式规则引擎** — 支持域名、路径、正则、内容类型、请求头五种匹配模式
- 🔧 **模块化管道架构** — 请求/响应处理流水线，可灵活组合多个处理器
- 📼 **请求录制与回放** — 完整记录 HTTP 会话，支持多格式导出（HAR/JSON/Markdown）
- 📊 **实时流量仪表盘** — 终端内可视化展示请求统计、带宽使用、错误率
- 🛡️ **内置安全策略绕过** — 开箱即用的 CORS、CSP、X-Frame-Options、HSTS 移除规则

---

### ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 🚫 **零依赖** | 纯 Python 标准库实现，`pip install` 后直接使用 |
| 🎯 **智能规则引擎** | 支持 domain / path / regex / content_type / header 五种匹配模式 |
| 🔧 **管道架构** | 模块化的请求/响应处理管道，支持自定义扩展 |
| 🛡️ **CORS 绕过** | 自动添加跨域响应头，解决前端跨域调试难题 |
| 🔒 **CSP 移除** | 自动移除内容安全策略，方便嵌入和测试 |
| 💉 **脚本注入** | 支持向 HTML 页面注入自定义 JavaScript 代码 |
| 📼 **请求录制** | 完整记录 HTTP 请求/响应对，自动保存到本地 |
| 🔁 **请求回放** | 一键回放录制的请求会话，支持循环模式 |
| 📤 **多格式导出** | 支持 HAR、JSON、Markdown 三种导出格式 |
| 📊 **流量仪表盘** | 实时展示请求统计、带宽使用、状态码分布 |
| 🚫 **请求拦截** | 基于规则拦截特定请求（广告、追踪器等） |
| ↪️ **请求重定向** | 基于规则将请求重定向到指定 URL |
| 🎭 **UA 伪装** | 自定义 User-Agent，模拟不同客户端环境 |
| 🌐 **HTTPS 支持** | 支持 HTTPS CONNECT 隧道代理 |

---

### 🚀 快速开始

#### 环境要求

- **Python 3.8+** （无需任何第三方依赖）

#### 安装

```bash
# 克隆仓库
git clone https://github.com/gitstq/ProxyForge.git
cd ProxyForge

# 安装（可选，也可直接运行）
pip install -e .
```

#### 启动代理

```bash
# 启动代理服务器（默认端口 8080）
python -m proxyforge start

# 启用详细日志
python -m proxyforge start -v

# 启用请求录制
python -m proxyforge start --record

# 自定义端口
python -m proxyforge start -p 9090
```

#### 配置代理

```bash
# 终端环境变量方式
export http_proxy=http://127.0.0.1:8080
export https_proxy=http://127.0.0.1:8080

# 或在浏览器中设置 HTTP 代理为 127.0.0.1:8080
```

---

### 📖 详细使用指南

#### 管理代理规则

```bash
# 查看所有规则
python -m proxyforge rules list

# 交互式添加规则
python -m proxyforge rules add

# 测试规则匹配
python -m proxyforge rules test https://example.com/api

# 导出规则
python -m proxyforge rules export -o my_rules.json

# 清空自定义规则
python -m proxyforge rules clear
```

#### 请求录制与回放

```bash
# 查看录制会话
python -m proxyforge record list

# 查看会话详情
python -m proxyforge record show -s session_20260506

# 回放会话
python -m proxyforge replay session_20260506

# 循环回放
python -m proxyforge replay session_20260506 --loop

# 导出为 HAR 格式
python -m proxyforge export session_20260506 -f har

# 导出为 Markdown 报告
python -m proxyforge export session_20260506 -f markdown
```

#### 流量仪表盘

```bash
# 查看总体流量统计
python -m proxyforge dashboard

# 查看特定会话详情
python -m proxyforge dashboard -s session_20260506
```

#### 配置文件

在项目根目录创建 `config.json`：

```json
{
  "proxy": {
    "host": "127.0.0.1",
    "port": 8080,
    "timeout": 30,
    "ssl_verify": true
  },
  "rules": {
    "cors_enabled": true,
    "csp_enabled": true,
    "auto_detect": true
  },
  "recorder": {
    "enabled": false,
    "save_dir": ".proxyforge/sessions",
    "filter_extensions": [".jpg", ".png", ".gif", ".ico"]
  }
}
```

---

### 💡 设计思路与迭代规划

**设计理念**：
- **极简主义** — 零外部依赖，一个文件即可运行
- **管道模式** — 请求/响应通过可组合的处理器管道，灵活且可扩展
- **规则驱动** — 所有行为通过规则配置，无需修改代码

**技术选型原因**：
- Python 标准库的 `http.server` 和 `http.client` 提供了完整的 HTTP 协议支持
- `ssl` 模块原生支持 HTTPS 隧道
- `json` 模块用于配置和录制数据的序列化
- `re` 模块提供强大的正则表达式匹配能力

**后续迭代计划**：
- [ ] 🔄 WebSocket 代理支持
- [ ] 📊 Web UI 管理面板
- [ ] 🔌 插件系统
- [ ] 📱 Docker 镜像发布
- [ ] 🌍 多语言文档扩展（日语、韩语、西班牙语）

---

### 📦 打包与部署

#### 作为库安装

```bash
pip install git+https://github.com/gitstq/ProxyForge.git
```

#### 作为独立工具运行

```bash
git clone https://github.com/gitstq/ProxyForge.git
cd ProxyForge
python -m proxyforge start
```

#### Docker 部署（规划中）

```bash
docker run -p 8080:8080 gitstq/proxyforge
```

---

### 🤝 贡献指南

欢迎贡献！请遵循以下步骤：

1. 🍴 Fork 本仓库
2. 🌿 创建特性分支：`git checkout -b feature/amazing-feature`
3. 💾 提交更改：`git commit -m 'feat: add amazing feature'`
4. 📤 推送分支：`git push origin feature/amazing-feature`
5. 🎉 提交 Pull Request

**提交规范**：
- `feat:` 新增功能
- `fix:` 修复问题
- `docs:` 文档更新
- `refactor:` 代码重构
- `test:` 测试相关
- `chore:` 构建/工具变更

---

### 📄 开源协议

本项目基于 [MIT License](LICENSE) 开源。

---

## 繁體中文

### 🎉 專案介紹

ProxyForge 是一款**輕量級智慧 Web 代理引擎**，專為開發者日常除錯和測試場景設計。它能夠幫助你輕鬆繞過 CORS 跨域限制、移除 CSP 內容安全策略、注入自訂腳本、錄製和回放 HTTP 請求——所有這一切，**零外部依賴**，純 Python 標準函式庫實作。

**💡 靈感來源**：在 Web 開發過程中，開發者經常遇到跨域請求被封鎖、內容安全策略限制嵌入、需要除錯第三方 API 回應等痛點。ProxyForge 旨在提供一個開箱即用、功能豐富的本機代理工具，讓這些常見問題迎刃而解。

**✨ 自研差異化亮點**：
- 🚫 **零外部依賴** — 純 Python 標準函式庫實作，無需安裝任何第三方套件
- 🎯 **正規表達式規則引擎** — 支援網域、路徑、正規表達式、內容類型、請求頭五種匹配模式
- 🔧 **模組化管道架構** — 請求/回應處理流水線，可靈活組合多個處理器
- 📼 **請求錄製與回放** — 完整記錄 HTTP 會話，支援多格式匯出（HAR/JSON/Markdown）
- 📊 **即時流量儀表板** — 終端內視覺化展示請求統計、頻寬使用、錯誤率
- 🛡️ **內建安全策略繞過** — 開箱即用的 CORS、CSP、X-Frame-Options、HSTS 移除規則

---

### ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 🚫 **零依賴** | 純 Python 標準函式庫實作，`pip install` 後直接使用 |
| 🎯 **智慧規則引擎** | 支援 domain / path / regex / content_type / header 五種匹配模式 |
| 🔧 **管道架構** | 模組化的請求/回應處理管道，支援自訂擴展 |
| 🛡️ **CORS 繞過** | 自動新增跨域回應頭，解決前端跨域除錯難題 |
| 🔒 **CSP 移除** | 自動移除內容安全策略，方便嵌入和測試 |
| 💉 **腳本注入** | 支援向 HTML 頁面注入自訂 JavaScript 程式碼 |
| 📼 **請求錄製** | 完整記錄 HTTP 請求/回應對，自動儲存到本機 |
| 🔁 **請求回放** | 一鍵回放錄製的請求會話，支援迴圈模式 |
| 📤 **多格式匯出** | 支援 HAR、JSON、Markdown 三種匯出格式 |
| 📊 **流量儀表板** | 即時展示請求統計、頻寬使用、狀態碼分佈 |
| 🚫 **請求攔截** | 基於規則攔截特定請求（廣告、追蹤器等） |
| ↪️ **請求重新導向** | 基於規則將請求重新導向到指定 URL |
| 🎭 **UA 偽裝** | 自訂 User-Agent，模擬不同客戶端環境 |
| 🌐 **HTTPS 支援** | 支援 HTTPS CONNECT 隧道代理 |

---

### 🚀 快速開始

#### 環境要求

- **Python 3.8+** （無需任何第三方依賴）

#### 安裝

```bash
# 克隆倉庫
git clone https://github.com/gitstq/ProxyForge.git
cd ProxyForge

# 安裝（可選，也可直接執行）
pip install -e .
```

#### 啟動代理

```bash
# 啟動代理伺服器（預設連接埠 8080）
python -m proxyforge start

# 啟用詳細日誌
python -m proxyforge start -v

# 啟用請求錄製
python -m proxyforge start --record

# 自訂連接埠
python -m proxyforge start -p 9090
```

#### 配置代理

```bash
# 終端環境變數方式
export http_proxy=http://127.0.0.1:8080
export https_proxy=http://127.0.0.1:8080

# 或在瀏覽器中設定 HTTP 代理為 127.0.0.1:8080
```

---

### 📖 詳細使用指南

#### 管理代理規則

```bash
# 查看所有規則
python -m proxyforge rules list

# 互動式新增規則
python -m proxyforge rules add

# 測試規則匹配
python -m proxyforge rules test https://example.com/api

# 匯出規則
python -m proxyforge rules export -o my_rules.json

# 清空自訂規則
python -m proxyforge rules clear
```

#### 請求錄製與回放

```bash
# 查看錄製會話
python -m proxyforge record list

# 查看會話詳情
python -m proxyforge record show -s session_20260506

# 回放會話
python -m proxyforge replay session_20260506

# 迴圈回放
python -m proxyforge replay session_20260506 --loop

# 匯出為 HAR 格式
python -m proxyforge export session_20260506 -f har

# 匯出為 Markdown 報告
python -m proxyforge export session_20260506 -f markdown
```

#### 流量儀表板

```bash
# 查看總體流量統計
python -m proxyforge dashboard

# 查看特定會話詳情
python -m proxyforge dashboard -s session_20260506
```

---

### 💡 設計思路與迭代規劃

**設計理念**：
- **極簡主義** — 零外部依賴，一個檔案即可執行
- **管道模式** — 請求/回應透過可組合的處理器管道，靈活且可擴展
- **規則驅動** — 所有行為透過規則配置，無需修改程式碼

**後續迭代計畫**：
- [ ] 🔄 WebSocket 代理支援
- [ ] 📊 Web UI 管理面板
- [ ] 🔌 插件系統
- [ ] 📱 Docker 映像檔發佈
- [ ] 🌍 多語言文件擴展（日語、韓語、西班牙語）

---

### 🤝 貢獻指南

歡迎貢獻！請遵循以下步驟：

1. 🍴 Fork 本倉庫
2. 🌿 建立特性分支：`git checkout -b feature/amazing-feature`
3. 💾 提交變更：`git commit -m 'feat: add amazing feature'`
4. 📤 推送分支：`git push origin feature/amazing-feature`
5. 🎉 提交 Pull Request

---

### 📄 開源協議

本專案基於 [MIT License](LICENSE) 開源。

---

## English

### 🎉 Introduction

ProxyForge is a **lightweight intelligent web proxy engine** designed for developers' daily debugging and testing workflows. It helps you easily bypass CORS restrictions, remove CSP headers, inject custom scripts, record and replay HTTP requests — all with **zero external dependencies**, built entirely on Python's standard library.

**💡 Inspiration**: During web development, developers frequently encounter blocked cross-origin requests, content security policy restrictions, and the need to debug third-party API responses. ProxyForge aims to provide an out-of-the-box, feature-rich local proxy tool that solves these common pain points effortlessly.

**✨ Differentiation Highlights**:
- 🚫 **Zero Dependencies** — Pure Python standard library, no third-party packages needed
- 🎯 **Regex Rule Engine** — Five matching modes: domain, path, regex, content_type, header
- 🔧 **Modular Pipeline** — Composable request/response processing pipeline
- 📼 **Request Recording** — Full HTTP session recording with multi-format export (HAR/JSON/Markdown)
- 📊 **Traffic Dashboard** — Real-time terminal visualization of request stats, bandwidth, and error rates
- 🛡️ **Built-in Security Bypass** — Out-of-the-box CORS, CSP, X-Frame-Options, HSTS removal rules

---

### ✨ Core Features

| Feature | Description |
|---------|-------------|
| 🚫 **Zero Dependencies** | Pure Python standard library, ready to use after `pip install` |
| 🎯 **Smart Rule Engine** | Five matching modes: domain / path / regex / content_type / header |
| 🔧 **Pipeline Architecture** | Modular request/response processing pipeline with custom extensions |
| 🛡️ **CORS Bypass** | Automatically adds cross-origin response headers |
| 🔒 **CSP Removal** | Automatically removes content security policy headers |
| 💉 **Script Injection** | Inject custom JavaScript into HTML pages |
| 📼 **Request Recording** | Full HTTP request/response pair recording |
| 🔁 **Request Replay** | One-click replay with loop mode support |
| 📤 **Multi-format Export** | HAR, JSON, and Markdown export formats |
| 📊 **Traffic Dashboard** | Real-time request stats, bandwidth, and status code distribution |
| 🚫 **Request Blocking** | Block specific requests based on rules (ads, trackers, etc.) |
| ↪️ **Request Redirect** | Redirect requests to specified URLs based on rules |
| 🎭 **UA Spoofing** | Custom User-Agent for simulating different client environments |
| 🌐 **HTTPS Support** | HTTPS CONNECT tunnel proxy support |

---

### 🚀 Quick Start

#### Requirements

- **Python 3.8+** (no third-party dependencies required)

#### Installation

```bash
# Clone the repository
git clone https://github.com/gitstq/ProxyForge.git
cd ProxyForge

# Install (optional, can also run directly)
pip install -e .
```

#### Start the Proxy

```bash
# Start proxy server (default port 8080)
python -m proxyforge start

# Enable verbose logging
python -m proxyforge start -v

# Enable request recording
python -m proxyforge start --record

# Custom port
python -m proxyforge start -p 9090
```

#### Configure Proxy

```bash
# Terminal environment variables
export http_proxy=http://127.0.0.1:8080
export https_proxy=http://127.0.0.1:8080

# Or set HTTP proxy to 127.0.0.1:8080 in your browser settings
```

---

### 📖 Usage Guide

#### Managing Proxy Rules

```bash
# List all rules
python -m proxyforge rules list

# Add a rule interactively
python -m proxyforge rules add

# Test rules against a URL
python -m proxyforge rules test https://example.com/api

# Export rules
python -m proxyforge rules export -o my_rules.json

# Clear custom rules
python -m proxyforge rules clear
```

#### Request Recording & Replay

```bash
# List recording sessions
python -m proxyforge record list

# Show session details
python -m proxyforge record show -s session_20260506

# Replay a session
python -m proxyforge replay session_20260506

# Loop replay
python -m proxyforge replay session_20260506 --loop

# Export as HAR format
python -m proxyforge export session_20260506 -f har

# Export as Markdown report
python -m proxyforge export session_20260506 -f markdown
```

#### Traffic Dashboard

```bash
# View overall traffic statistics
python -m proxyforge dashboard

# View specific session details
python -m proxyforge dashboard -s session_20260506
```

---

### 💡 Design Philosophy & Roadmap

**Design Principles**:
- **Minimalism** — Zero external dependencies, single-command execution
- **Pipeline Pattern** — Composable processor pipeline for flexible request/response handling
- **Rule-Driven** — All behaviors configurable through rules, no code modification needed

**Roadmap**:
- [ ] 🔄 WebSocket proxy support
- [ ] 📊 Web UI management panel
- [ ] 🔌 Plugin system
- [ ] 📱 Docker image release
- [ ] 🌍 Extended language docs (Japanese, Korean, Spanish)

---

### 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. 🍴 Fork this repository
2. 🌿 Create a feature branch: `git checkout -b feature/amazing-feature`
3. 💾 Commit your changes: `git commit -m 'feat: add amazing feature'`
4. 📤 Push the branch: `git push origin feature/amazing-feature`
5. 🎉 Submit a Pull Request

**Commit Convention**:
- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation update
- `refactor:` Code refactoring
- `test:` Test related
- `chore:` Build/tooling changes

---

### 📄 License

This project is licensed under the [MIT License](LICENSE).

---

**Made with ❤️ by [ProxyForge Team](https://github.com/gitstq/ProxyForge)**
