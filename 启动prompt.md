### **给AI开发助S手的启动Prompt (Startup Prompt for AI Development Assistant)**

**## 1. 项目目标 (Project Goal)**

我正在开发一个智能Agent，用于在我们的内部软件包构建完成后，自动检查其质量。该Agent的后端将是一个基于Python的MCP (Model Context Protocol) 服务。你的角色是作为我的AI结对程序员，帮助我构建这项服务。

**## 2. 背景与术语 (Background & Terminology)**

我们公司使用一套特定的系统进行软件管理和版本控制：
* **CMC (Cloud Manage Configuration):** 用于管理所有软件包的内部平台。
* **CB (Continuous Build):** 我们的CI/CD系统（如Jenkins/GitLab CI），负责自动化构建。
* **B版本 (Build version):** 由CB系统为每次变更自动生成的开发构建版本。**这是我们需要分析的对象**。
* **C版本 (Candidate version):** 一个被提拔用于测试的B版本。多个B版本可以同属于一个C版本。

**## 3. 需解决的核心问题 (Core Problem to Solve)**

B版本的软件包有时会存在缺陷（例如：缺少文件、内容不正确、遗漏依赖项）。这些问题常常在测试或集成阶段后期才被发现，这既效率低下又成本高昂。我们的目标是创建这个Agent，在B版本构建完成后立即执行“智能化检查”，从而尽早发现并拦截有问题的构建。

**## 4. 技术栈 (Technical Stack)**

* **语言 (Language):** Python
* **框架 (Framework):** `fastmcp`
* **包管理器 (Package Manager):** `uv`

**## 5. 初步焦点：任务1 - 目录结构与软件包大小分析**

我们将从实现第一个检查机制开始。其核心思想是，将一个新创建的B版本与一个从**同一个C版本**下近期历史B版本中提取出的“基准画像”进行比较。

**## 6. 详细工作流程 (Detailed Workflow)**

以下是Agent需要执行的精确流程，**尤其要注意数据准备阶段**：

**阶段一：数据准备 (Data Preparation)**
这是所有分析的基础。对于**任何给定的B版本号**，Agent必须执行以下操作：
1.  **执行下载命令:** 使用Python的`subprocess`模块，在shell中执行公司内部命令来下载软件包。命令格式为：`company-command pull "B版本号" -ap "本地临时路径"`。
2.  **进行深度解压:** 下载到本地的是一个文件夹，其内容复杂，可能包含文件、子文件夹和多种格式的压缩包（`zip`, `tar`, `tar.gz`等），且压缩包内可能还有嵌套的压缩包。Agent必须能**递归地、一层一层地解压所有压缩包**，直到工作目录下只剩下明文的文件和文件夹。
3.  **返回清洁路径:** 此阶段完成后，返回包含所有解压后内容的本地临时目录的路径。

**阶段二：执行分析 (Execution of Analysis)**
1.  **触发 (Trigger):** Agent接收到一个需要分析的`current_b_version_id`。
2.  **分析当前构建:** 调用**阶段一**的逻辑，下载并完全解压`current_b_version_id`的包。然后遍历解压后的目录，生成其完整的文件结构和大小信息。
3.  **获取历史基准:**
    * 首先，确定`current_b_version_id`所属的父`c_version_id`。
    * 然后，找到该C版本下最新的2-3个历史B版本。
    * 对这几个历史B版本**逐一执行阶段一的“数据准备”逻辑**，获取它们各自完全解压后的数据。
4.  **生成基准画像:** 整合所有历史B版本的数据，创建一个“标准基准画像”，定义出：
    * 必须存在的“核心文件”列表。
    * 正常情况下文件大小的平均值和可接受的浮动范围。
    * 软件包总大小的预期范围。
5.  **比对与分析:** 将当前B版本的信息与“标准基准画像”进行比对，找出所有差异点（如文件缺失/新增、大小异常等）。
6.  **输出报告:** 生成一份结构化的JSON分析报告，包含总体状态（`PASS`, `FAIL`, `WARN`）和详细的差异列表。
7.  **清理 (Cleanup):** 确保所有在过程中创建的本地临时文件夹和文件都被彻底删除。

**## 7. 我的第一个请求 (My First Request)**

请帮助我开始编写这个`fastmcp`服务的代码。

**行动指令 (Action):** 请生成项目的初始Python代码结构。代码应包括：
1.  一个主文件（例如 `agent_service.py`），用于设置基本的`fastmcp`应用。
2.  一个核心的**数据准备函数**，例如 `_prepare_package_data(b_version_id: str) -> str:`，它需要实现**工作流程阶段一**的逻辑（调用命令行、递归解压），并返回解压后数据所在的本地路径。请使用`subprocess`, `zipfile`, `tarfile`等库。
3.  一个顶层的**分析函数骨架**，例如 `analyze_build_structure(b_version_id: str) -> dict:`，它将调用`_prepare_package_data`并编排整个分析流程。
4.  使用Pydantic模型来定义清晰的数据结构，用于存放文件信息和最终的JSON报告。
5.  在需要获取C版本等元信息的地方，先使用占位符函数（如 `_get_metadata_from_cmc(...)`）。我们的重点是先实现数据处理和核心分析逻辑。