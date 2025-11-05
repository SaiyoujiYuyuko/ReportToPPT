# ReportToPPT

## 项目愿景
ReportToPPT 致力于构建一个自动化工具链，能够读取超长篇幅的业务或科研报告，提炼关键信息，并快速生成结构化的汇报材料（PPT 与讲稿）。该项目希望帮助团队在面对十万字以上的文本时，也能高效完成内容概括、视觉呈现与口头汇报准备。

## 核心功能规划
1. **提取报告目录**：自动解析并生成报告目录树，为后续定位章节提供索引。
2. **提取关键信息**：结合目录结构和语义分析，抽取关键事实、数据与结论。
3. **生成 PPT 大纲**：基于关键信息构建章节化的幻灯片大纲。
4. **细化幻灯片内容**：按大纲逐章回读原文，补充详情、指标与引用，确保信息完整准确。
5. **设计幻灯片视觉风格**：根据输入的设计提示词，为每一页生成主题一致、排版精美的幻灯片设计方案。
6. **导出 PPT 与讲稿**：输出每页幻灯片内容、相应讲稿，以及可直接用于演示的文档。

## 技术栈与关键依赖
- **编程语言**：Python 3.10+。
- **模型服务**：OpenAI API（文本嵌入、摘要、内容生成、风格提示）。
- **文本解析**：`pdfminer.six` / `pypdf`、`python-docx` 等按文件类型适配的解析器。
- **任务调度**：Celery + Redis（处理长耗时任务，支持分步回调与断点续跑）。
- **存储**：SQLite/PostgreSQL 保存任务、提取结果与生成的 PPT 元数据，MinIO/本地文件系统存储原始报告与导出的文件。
- **GUI 前端**：PyQt6 / Electron+React（二选一）实现桌面级上传、进度可视化界面。
- **后端接口**：FastAPI 提供任务创建、状态查询、生成结果下载等 RESTful API。
- **部署环境**：初期针对 Windows 可执行程序打包，后续提供 Docker 镜像以便跨平台部署。

## 系统架构概览
```
GUI 客户端 → FastAPI 后端 → 任务队列（Celery） → 分步处理器
                                       ↓                ↓
                                    数据库          模型调用（OpenAI）
                                       ↓                ↓
                                   文件存储 ← PPT 渲染服务 ← 模板/主题
```

- **GUI 客户端**：支持用户登录、报告文件上传、输入 PPT 风格提示词、查看执行进度、下载结果。
- **后端服务**：负责鉴权、文件接收、任务拆分、对外提供处理状态与结果。
- **处理器集群**：按六大步骤划分子任务（目录提取、关键信息提炼、PPT 大纲生成、内容补全、设计渲染、讲稿生成），每个子任务封装为可复用的 Celery 任务，便于水平扩展。
- **OpenAI 集成层**：统一封装 API 调用，包括速率限制、重试策略、上下文缓存与成本监控。
- **模板与渲染层**：利用 `python-pptx` 或者自定义模板引擎，结合模型输出的幻灯片描述，生成可下载的 PPT 文件与配套讲稿。

## 模型与基础设施约束
- **OpenAI 在线调用**：所有模型推理均通过 OpenAI 官方 API 完成，需支持密钥管理、速率控制与成本统计。
- **可替换模型接口**：统一封装 API 调用层，方便后续接入 Azure OpenAI 或自建服务。
- **简单易维护的 GUI**：优先选择 PyQt6 构建，以减少依赖并方便 Windows 打包；界面逻辑保持模块化，便于调试与扩展。
- **部署策略**：
  - **阶段一**：使用 PyInstaller / cx_Freeze 将 Python 程序打包为 Windows 独立运行程序。
  - **阶段二**：在后端服务稳定后提供 Dockerfile，支持容器化部署与 CI/CD 集成。

## 数据处理流水线
1. **上传与预处理**：GUI 将原始报告上传至后端，后端完成格式识别、切页缓存与文本清洗。
2. **章节目录构建**：调用解析器提取目录，若缺失则使用 OpenAI 模型对全文结构进行推断并生成目录树。
3. **文档分块与嵌入**：按章节与语义对文本分块，生成嵌入向量，为后续检索与重点提取提供基础。
4. **关键信息提炼**：借助向量检索 + 模型问答，抽取事实、数据、图表说明、结论等要点。
5. **PPT 大纲生成**：依据提炼结果生成章节层级、页级标题与重点要素。
6. **内容细化**：分页调用模型回读对应文本块，补充说明、原文引用及数据来源。
7. **视觉设计与模板映射**：根据用户输入的设计关键词，从预设模板库中选取或生成主题，映射到 PPT 结构并生成排版指令。
8. **讲稿生成与导出**：为每页 PPT 生成对应讲稿，最终输出 PPT 文件、Markdown/文本讲稿以及摘要报告。

## GUI 交互设计要点
- **文件上传与任务创建**：支持大文件断点续传与多格式（PDF、Word、Markdown）导入。
- **步骤进度可视化**：以进度条或时间轴展示六个核心阶段的实时状态，提供失败重试入口。
- **参数配置面板**：允许调整摘要粒度、幻灯片页数范围、主题风格关键词、讲稿语气等选项。
- **结果预览与导出**：在客户端内直接预览 PPT 结构与讲稿摘要，一键导出 PPT、PDF、讲稿文本。
- **日志与成本提示**：展示模型调用耗时、Token 消耗与费用预估，便于用户管控成本。

## 开源协议
本项目采用 MIT License，具体条款如下：

```
MIT License

Copyright (c) 2025 ReportToPPT Contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```